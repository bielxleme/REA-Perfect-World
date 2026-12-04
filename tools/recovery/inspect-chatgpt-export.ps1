[CmdletBinding()]
param(
  [Parameter(Mandatory = $true)]
  [string]$ZipPath,
  [ValidateSet('Inventory', 'Extract')]
  [string]$Mode = 'Inventory',
  [string]$TitlePattern = 'REA.*Perfect World|Perfect World',
  [string]$OutputPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Read-ZipText([System.IO.Compression.ZipArchive]$Archive, [string]$Name) {
  $entry = $Archive.GetEntry($Name)
  if ($null -eq $entry) { throw "Missing required export entry: $Name" }
  $reader = [System.IO.StreamReader]::new($entry.Open())
  try { return $reader.ReadToEnd() } finally { $reader.Dispose() }
}

function Get-PropertyValue($Object, [string]$Name) {
  if ($null -eq $Object) { return $null }
  $property = $Object.PSObject.Properties[$Name]
  if ($null -eq $property) { return $null }
  return $property.Value
}

function Sanitize-Text([string]$Text) {
  if ([string]::IsNullOrWhiteSpace($Text)) { return '' }
  $value = $Text
  $value = [regex]::Replace($value, '(?i)\b(?:sk|rk|pk)_[A-Za-z0-9_\-]{12,}\b', '[redacted-token]')
  $value = [regex]::Replace($value, '(?i)\b(?:bearer|api[_ -]?key|token)\s*[:=]\s*[^\s,;]+', '$1: [redacted]')
  $value = [regex]::Replace($value, '(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b', '[redacted-email]')
  $value = [regex]::Replace($value, 'https?://[^\s\]\)>,]+', {
    param($match)
    try {
      $uri = [uri]$match.Value
      if ($uri.Host -match '(?i)chatgpt\.com|openai\.com') { return '[redacted-chatgpt-link]' }
      return "$($uri.Scheme)://$($uri.Host)$($uri.AbsolutePath)"
    } catch { return '[redacted-link]' }
  })
  return $value
}

function Get-MessageText($Message) {
  $content = Get-PropertyValue $Message 'content'
  if ($null -eq $content) { return '' }
  $parts = Get-PropertyValue $content 'parts'
  if ($null -ne $parts) {
    $items = @($parts | ForEach-Object {
      if ($_ -is [string]) { $_ } elseif ($null -ne $_) { $_ | Out-String } else { '' }
    })
    return ($items -join "`n")
  }
  $text = Get-PropertyValue $content 'text'
  if ($null -ne $text) { return [string]$text }
  return ''
}

$archive = [System.IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $ZipPath))
try {
  $raw = Read-ZipText $archive 'conversations.json'
  $conversations = @($raw | ConvertFrom-Json -Depth 100)
} finally {
  $archive.Dispose()
}

$candidates = @($conversations | Where-Object { ([string](Get-PropertyValue $_ 'title')) -match $TitlePattern })
if ($Mode -eq 'Inventory') {
  $inventory = @($candidates | ForEach-Object {
    $mapping = Get-PropertyValue $_ 'mapping'
    [pscustomobject]@{
      conversation_id = [string]((Get-PropertyValue $_ 'conversation_id') ?? (Get-PropertyValue $_ 'id'))
      title = Sanitize-Text ([string](Get-PropertyValue $_ 'title'))
      create_time = Get-PropertyValue $_ 'create_time'
      update_time = Get-PropertyValue $_ 'update_time'
      mapping_nodes = @($mapping.PSObject.Properties).Count
      current_node = [string](Get-PropertyValue $_ 'current_node')
    }
  })
  $inventory | ConvertTo-Json -Depth 5
  exit 0
}

if ($candidates.Count -ne 1) {
  throw "Extract requires exactly one matching conversation; found $($candidates.Count). Refine -TitlePattern."
}
if ([string]::IsNullOrWhiteSpace($OutputPath)) { throw 'Extract requires -OutputPath.' }

$conversation = $candidates[0]
$nodes = @{}
foreach ($property in (Get-PropertyValue $conversation 'mapping').PSObject.Properties) { $nodes[$property.Name] = $property.Value }
$chain = [System.Collections.Generic.List[object]]::new()
$cursor = [string](Get-PropertyValue $conversation 'current_node')
while (-not [string]::IsNullOrWhiteSpace($cursor) -and $nodes.ContainsKey($cursor)) {
  $node = $nodes[$cursor]
  $chain.Add([pscustomobject]@{ id = $cursor; node = $node })
  $cursor = [string](Get-PropertyValue $node 'parent')
}
$chain.Reverse()

$messages = [System.Collections.Generic.List[object]]::new()
$order = 0
foreach ($item in $chain) {
  $message = Get-PropertyValue $item.node 'message'
  if ($null -eq $message) { continue }
  $author = Get-PropertyValue $message 'author'
  $content = Get-PropertyValue $message 'content'
  $metadata = Get-PropertyValue $message 'metadata'
  $attachments = Get-PropertyValue $metadata 'attachments'
  $attachmentCount = if ($null -eq $attachments) { 0 } else { @($attachments).Count }
  $metadataKeys = if ($null -eq $metadata) { @() } else { @($metadata.PSObject.Properties.Name | Sort-Object) }
  $messages.Add([pscustomobject]@{
    order = $order
    id = $item.id
    parent_id = [string](Get-PropertyValue $item.node 'parent')
    create_time = Get-PropertyValue $message 'create_time'
    author_role = [string](Get-PropertyValue $author 'role')
    content_type = [string](Get-PropertyValue $content 'content_type')
    text_sanitized = Sanitize-Text (Get-MessageText $message)
    attachment_count = $attachmentCount
    metadata_keys = $metadataKeys
  })
  $order += 1
}

$output = [pscustomobject]@{
  schema = 'rea-chatgpt-export-sanitized-v1'
  generated_utc = (Get-Date).ToUniversalTime().ToString('o')
  source = [pscustomobject]@{
    type = 'official_chatgpt_export'
    raw_archive = 'outside_repository'
    conversation_id = [string]((Get-PropertyValue $conversation 'conversation_id') ?? (Get-PropertyValue $conversation 'id'))
    title = Sanitize-Text ([string](Get-PropertyValue $conversation 'title'))
    create_time = Get-PropertyValue $conversation 'create_time'
    update_time = Get-PropertyValue $conversation 'update_time'
    canonical_message_count = $messages.Count
    noncanonical_mapping_nodes = $nodes.Count - $chain.Count
  }
  messages = $messages
}

$directory = Split-Path -Parent $OutputPath
if (-not [string]::IsNullOrWhiteSpace($directory)) { New-Item -ItemType Directory -Force -Path $directory | Out-Null }
$output | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $OutputPath -Encoding utf8NoBOM
Write-Output "Wrote sanitized canonical transcript with $($messages.Count) messages to $OutputPath"
