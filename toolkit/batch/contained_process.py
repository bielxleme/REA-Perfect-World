"""A Windows child process that is born inside a Job Object.

``subprocess`` cannot name a job at creation time (its attribute list only takes handles), and
assigning the job afterwards leaves a moment in which the child is outside it.  This passes
``PROC_THREAD_ATTRIBUTE_JOB_LIST`` to ``CreateProcessW``, so there is no such moment.  Only the
small part of the ``Popen`` interface the batch coordinator uses is offered.
"""

from __future__ import annotations

import ctypes
import os
import subprocess
import threading
import time
from ctypes import wintypes
from pathlib import Path

EXTENDED_STARTUPINFO_PRESENT = 0x00080000
CREATE_UNICODE_ENVIRONMENT = 0x00000400
STARTF_USESTDHANDLES = 0x00000100
PROC_THREAD_ATTRIBUTE_HANDLE_LIST = 0x00020002
PROC_THREAD_ATTRIBUTE_JOB_LIST = 0x0002000D
INFINITE = 0xFFFFFFFF
WAIT_OBJECT_0 = 0
STILL_ACTIVE = 259


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("lpReserved", wintypes.LPWSTR), ("lpDesktop", wintypes.LPWSTR),
                ("lpTitle", wintypes.LPWSTR), ("dwX", wintypes.DWORD), ("dwY", wintypes.DWORD),
                ("dwXSize", wintypes.DWORD), ("dwYSize", wintypes.DWORD), ("dwXCountChars", wintypes.DWORD),
                ("dwYCountChars", wintypes.DWORD), ("dwFillAttribute", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("wShowWindow", wintypes.WORD), ("cbReserved2", wintypes.WORD), ("lpReserved2", ctypes.c_void_p),
                ("hStdInput", wintypes.HANDLE), ("hStdOutput", wintypes.HANDLE), ("hStdError", wintypes.HANDLE)]


class STARTUPINFOEXW(ctypes.Structure):
    _fields_ = [("StartupInfo", STARTUPINFOW), ("lpAttributeList", ctypes.c_void_p)]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [("hProcess", wintypes.HANDLE), ("hThread", wintypes.HANDLE),
                ("dwProcessId", wintypes.DWORD), ("dwThreadId", wintypes.DWORD)]


def _kernel32() -> ctypes.WinDLL:
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.InitializeProcThreadAttributeList.argtypes = (ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(ctypes.c_size_t))
    kernel32.UpdateProcThreadAttribute.argtypes = (ctypes.c_void_p, wintypes.DWORD, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p)
    kernel32.DeleteProcThreadAttributeList.argtypes = (ctypes.c_void_p,)
    kernel32.CreateProcessW.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(PROCESS_INFORMATION))
    kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel32.WaitForSingleObject.restype = wintypes.DWORD
    kernel32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    return kernel32


class ContainedProcess:
    """A child with piped text streams whose every instruction runs inside ``job_handles``.

    The jobs are given outermost first; each one after the first becomes nested in the previous.
    """

    def __init__(self, args: list[str], *, cwd: str | Path, job_handles: tuple[int, ...]) -> None:
        import msvcrt

        self.args, self.returncode, self._handle = args, None, None
        self._kernel32 = _kernel32()
        self._readers: list[threading.Thread] | None = None
        self._output: list[str] = ["", ""]
        pipes = [os.pipe() for _ in range(3)]  # stdin, stdout, stderr
        child = [pipes[0][0], pipes[1][1], pipes[2][1]]
        parent = [pipes[0][1], pipes[1][0], pipes[2][0]]
        try:
            handles = (wintypes.HANDLE * 3)(*(msvcrt.get_osfhandle(fd) for fd in child))
            for handle in handles:
                os.set_handle_inheritable(handle, True)
            jobs = (wintypes.HANDLE * len(job_handles))(*job_handles)
            self._handle, self.pid = self._create(args, str(cwd), handles, jobs)
        except BaseException:
            for fd in parent:
                os.close(fd)
            raise
        finally:
            for fd in child:
                os.close(fd)
        self.stdin = os.fdopen(parent[0], "w", errors="replace")
        self.stdout = os.fdopen(parent[1], "r", errors="replace")
        self.stderr = os.fdopen(parent[2], "r", errors="replace")

    def _create(self, args: list[str], cwd: str, handles: ctypes.Array, jobs: ctypes.Array) -> tuple[int, int]:
        kernel32 = self._kernel32
        size = ctypes.c_size_t()
        kernel32.InitializeProcThreadAttributeList(None, 2, 0, ctypes.byref(size))
        attributes = ctypes.create_string_buffer(size.value)
        if not kernel32.InitializeProcThreadAttributeList(attributes, 2, 0, ctypes.byref(size)):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            for attribute, value in ((PROC_THREAD_ATTRIBUTE_HANDLE_LIST, handles), (PROC_THREAD_ATTRIBUTE_JOB_LIST, jobs)):
                if not kernel32.UpdateProcThreadAttribute(attributes, 0, attribute, value, ctypes.sizeof(value), None, None):
                    raise ctypes.WinError(ctypes.get_last_error())
            startup = STARTUPINFOEXW()
            startup.StartupInfo.cb = ctypes.sizeof(startup)
            startup.StartupInfo.dwFlags = STARTF_USESTDHANDLES
            startup.StartupInfo.hStdInput, startup.StartupInfo.hStdOutput, startup.StartupInfo.hStdError = handles
            startup.lpAttributeList = ctypes.addressof(attributes)
            information = PROCESS_INFORMATION()
            command = ctypes.create_unicode_buffer(subprocess.list2cmdline(args))
            flags = EXTENDED_STARTUPINFO_PRESENT | CREATE_UNICODE_ENVIRONMENT
            if not kernel32.CreateProcessW(None, command, None, None, True, flags, None, cwd, ctypes.byref(startup), ctypes.byref(information)):
                raise ctypes.WinError(ctypes.get_last_error())
        finally:
            kernel32.DeleteProcThreadAttributeList(attributes)
        kernel32.CloseHandle(information.hThread)
        return information.hProcess, information.dwProcessId

    def poll(self) -> int | None:
        if self.returncode is None and self._kernel32.WaitForSingleObject(self._handle, 0) == WAIT_OBJECT_0:
            code = wintypes.DWORD(STILL_ACTIVE)
            if not self._kernel32.GetExitCodeProcess(self._handle, ctypes.byref(code)):
                raise ctypes.WinError(ctypes.get_last_error())
            self.returncode = code.value
        return self.returncode

    def wait(self, timeout: float | None = None) -> int:
        milliseconds = INFINITE if timeout is None else int(max(timeout, 0) * 1000)
        self._kernel32.WaitForSingleObject(self._handle, milliseconds)
        if self.poll() is None:
            raise subprocess.TimeoutExpired(self.args, timeout)
        return self.returncode

    def kill(self) -> None:
        if self.poll() is None and not self._kernel32.TerminateProcess(self._handle, 1):
            error = ctypes.get_last_error()
            if self.poll() is None:  # a process that just ended refuses termination too
                raise ctypes.WinError(error)

    terminate = kill

    def communicate(self, input: str | None = None, timeout: float | None = None) -> tuple[str, str]:
        deadline = None if timeout is None else time.monotonic() + timeout
        remaining = lambda: None if deadline is None else max(deadline - time.monotonic(), 0)
        if not self.stdin.closed:
            try:
                if input is not None:
                    self.stdin.write(input)
                self.stdin.close()
            except OSError:  # the child ended without reading; its output says why
                pass
        if self._readers is None:
            def read(index: int, stream) -> None:
                self._output[index] = stream.read()
                stream.close()
            self._readers = [threading.Thread(target=read, args=(index, stream), daemon=True)
                             for index, stream in enumerate((self.stdout, self.stderr))]
            for reader in self._readers:
                reader.start()
        self.wait(remaining())
        for reader in self._readers:
            reader.join(remaining())
            if reader.is_alive():
                raise subprocess.TimeoutExpired(self.args, timeout)
        return self._output[0], self._output[1]

    def __del__(self) -> None:
        if getattr(self, "_handle", None):
            self._kernel32.CloseHandle(self._handle)
            self._handle = None
