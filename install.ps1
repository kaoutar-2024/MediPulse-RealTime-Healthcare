param([ValidateSet("lite","full")][string]$Mode="lite")
Set-Location $PSScriptRoot
$env:FULL="0"
if ($Mode -eq "full") {
  $env:FULL="1"
  docker compose --profile full up -d --build
} else {
  docker compose up -d --build --remove-orphans
}
exit $LASTEXITCODE
