"""Perfil interativo EXPERIMENTAL do supervisor: só para jogar e aceitar no cliente, fora da CI.

Uso, da raiz (REA_GODOT e REA_DOTNET definidos):
    python -B game/tools/play.py [--memory-mb 640..1024] [--seconds 300..7200] <godot de REA_GODOT> <argumentos do Godot>

Padrões: 1024 MiB (também o máximo), 3600 s e início só com 2560 MiB livres (orçamento + 1536). Valor fora
da faixa é recusado, nunca ajustado; atingir a meta experimental de 80% não é garantido e o orçamento não sobe sozinho.
Reusa o contained.py sem mudar a contenção: mesmo Job Object, observador da árvore, encerramento comprovado
e registro de falhas. Só memória, duração e piso para iniciar diferem do Econômico. Executar este arquivo é
a ativação: nenhum módulo da CI o usa e nenhuma variável de ambiente muda o orçamento ou a duração.
"""
import dataclasses
import os
import re
import shutil
import sys
import threading
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import contained  # noqa: E402

MEMORY_MB = (640, 1024, 1024)  # mínimo, padrão, máximo
SECONDS = (300, 3600, 7200)
SUPERVISOR_MB = 64
FREE_MARGIN_MB = 1536
WARNING_SECONDS = 300
TARGET_PERCENT = 80  # meta experimental de uso do orçamento
OPTIONS = {"--memory-mb": "memory_mb", "--seconds": "seconds"}


class Refused(ValueError):
    pass


def profile(memory_mb=MEMORY_MB[1], seconds=SECONDS[1]):
    """O perfil interativo; CPU, processos, piso em execução e saída são os do Econômico."""
    for name, value, (low, _, high) in (("--memory-mb", memory_mb, MEMORY_MB), ("--seconds", seconds, SECONDS)):
        if type(value) is not int or not low <= value <= high:
            raise Refused(f"{name} aceita um inteiro de {low} a {high}; veio {value!r}")
    return dataclasses.replace(contained.ECONOMIC, job_memory_mb=memory_mb, total_memory_mb=memory_mb + SUPERVISOR_MB,
                               seconds=seconds, start_free_mb=memory_mb + FREE_MARGIN_MB)


def require_godot(executable):
    configured = os.environ.get("REA_GODOT")
    found = executable if os.path.isabs(executable) else shutil.which(executable)
    if not configured or not found or contained.same_file(found) != contained.same_file(configured):
        raise Refused("o perfil interativo só inicia o Godot configurado em REA_GODOT")


def parse(argv):
    """(perfil, comando). As opções vêm antes do comando; o que vem depois é do Godot, sem leitura."""
    rest, chosen = list(argv), {}
    while rest and rest[0].startswith("-"):
        name = rest.pop(0)
        if name not in OPTIONS:
            raise Refused(f"opção desconhecida: {name}")
        if OPTIONS[name] in chosen:
            raise Refused(f"{name} repetida")
        if not rest or not re.fullmatch(r"[0-9]{1,9}", rest[0]):
            raise Refused(f"{name} exige um número inteiro")
        chosen[OPTIONS[name]] = int(rest.pop(0))
    selected = profile(**chosen)
    if not rest:
        raise Refused("falta o comando do Godot")
    require_godot(rest[0])
    return selected, rest


def note(text):
    print(f"perfil interativo: {text}", file=sys.stderr, flush=True)


def deadline_warning(seconds):
    """Temporizador do aviso no terminal; o jogo não o mostra."""
    left = min(seconds, WARNING_SECONDS)
    timer = threading.Timer(max(seconds - left, 2), note, (f"faltam {left} s para o prazo; salve o jogo agora",))
    timer.daemon = True
    return timer


def margin(measures, budget):
    peak = measures["peak_job_mib"]
    share = 100 * peak / budget
    text = f"pico do job {peak} MiB de {budget} MiB ({share:.1f}%); meta experimental: até {TARGET_PERCENT}%"
    if peak > budget:
        return text + ". Houve alocação negada (o pico inclui o pedido recusado)"
    if share > TARGET_PERCENT:
        return text + ". Acima da meta; o orçamento não muda sozinho"
    return text


def main(argv):
    if argv in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    try:
        selected, command = parse(argv)
    except Refused as refusal:
        note(f"recusado: {refusal} (--help mostra o uso)")
        return 2
    note(f"EXPERIMENTAL: job {selected.job_memory_mb} MiB, prazo {selected.seconds} s, "
         f"início com {selected.start_free_mb} MiB livres")
    warning = deadline_warning(selected.seconds)
    warning.start()
    try:
        code, out, err, measures = contained.run(command, os.getcwd(), selected)
    except contained.Blocked as blocked:
        print(contained.describe(blocked))
        if str(blocked).startswith(f"BLOCKED: exceeded {selected.seconds} s"):
            note("o prazo acabou e o supervisor fechou o jogo; o que veio depois do último save gravado se perdeu")
        return 75
    except KeyboardInterrupt:
        note("interrompido; o supervisor encerrou o jogo (interrupção não gera registro de falha)")
        return 130
    finally:
        warning.cancel()
    sys.stdout.buffer.write(out)
    sys.stderr.buffer.write(err)
    sys.stdout.flush()
    print(measures)
    note(margin(measures, selected.job_memory_mb))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
