param(
  [Parameter(Mandatory = $true)]
  [string]$BotToken,

  [Parameter(Mandatory = $true)]
  [string]$PublicBackendUrl,

  [Parameter(Mandatory = $true)]
  [string]$SourceSecret,

  [switch]$DropPendingUpdates
)

$ErrorActionPreference = "Stop"

$baseUrl = $PublicBackendUrl.TrimEnd("/")
$webhookUrl = "$baseUrl/api/telegram/webhook/$SourceSecret"
$apiBase = "https://api.telegram.org/bot$BotToken"

$payload = @{
  url = $webhookUrl
  allowed_updates = @("message", "channel_post", "edited_message", "edited_channel_post")
  drop_pending_updates = [bool]$DropPendingUpdates
} | ConvertTo-Json -Depth 4 -Compress

$setResult = Invoke-RestMethod -Uri "$apiBase/setWebhook" -Method Post -ContentType "application/json" -Body $payload
$info = Invoke-RestMethod -Uri "$apiBase/getWebhookInfo" -Method Get

[PSCustomObject]@{
  SetWebhookOk = $setResult.ok
  Description = $setResult.description
  WebhookUrlConfigured = ($info.result.url -eq $webhookUrl)
  WebhookUrl = $info.result.url
  PendingUpdateCount = $info.result.pending_update_count
  LastErrorDate = $info.result.last_error_date
  LastErrorMessage = $info.result.last_error_message
  AllowedUpdates = ($info.result.allowed_updates -join ",")
} | Format-List
