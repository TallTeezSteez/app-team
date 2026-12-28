# For when an app's GitHub repo was replaced by a new one with the same name: swaps this computer's folder for a fresh copy.
# The old folder is moved to Developer\Archive as <name>-old, never deleted. Settings files GitHub doesn't hold (.env*, data) are copied over.
# Close the editor and anything running from the folders first. Safe to run again.
param([string[]]$Names = @('beacon', 'cairn', 'drift', 'fps-counter', 'kitted', 'tagged', 'theme', 'updraft'), [string]$Owner = 'TallTeezSteez')
& {
  $dev = Join-Path $HOME 'Developer'
  if (-not (Test-Path $dev)) { Write-Host "STOPPED: there's no Developer folder here." -ForegroundColor Red; return }
  if (-not (Get-Command git -ErrorAction SilentlyContinue)) { Write-Host "STOPPED: git isn't on this computer." -ForegroundColor Red; return }
  $archive = Join-Path $dev 'Archive'
  New-Item -ItemType Directory -Force $archive | Out-Null

  # Folders in Developer, or one level down, that hold a git copy. Archive is left alone.
  $spots = @(Get-ChildItem $dev -Directory | Where-Object { $_.Name -ne 'Archive' })
  $spots += @($spots | Where-Object { -not (Test-Path (Join-Path $_.FullName '.git')) } | ForEach-Object { Get-ChildItem $_.FullName -Directory })
  $trouble = 0

  foreach ($name in $Names) {
    $url = "https://github.com/$Owner/$name"
    $mine = @($spots | Where-Object { (Test-Path (Join-Path $_.FullName '.git') -PathType Container) -and ((git -C $_.FullName config --get remote.origin.url) -match "[/:]$Owner/$name(\.git)?/?$") })
    if ($mine.Count -eq 0) { Write-Host "  -     $name isn't on this computer"; continue }
    foreach ($folder in $mine) {
      $path = $folder.FullName
      # Already the new one: its history starts with the public version.
      $first = @(git -C $path log --max-parents=0 --format=%s HEAD)
      if ($first.Count -eq 1 -and $first[0] -in 'First public version', 'Kitted, open source') { Write-Host "  ok    $name is already the new copy"; continue }

      $fresh = Join-Path $folder.Parent.FullName "$($folder.Name)-new"
      if (Test-Path $fresh) { Write-Host "  SKIP  ${name}: $fresh is in the way" -ForegroundColor Red; $trouble++; continue }
      git clone --quiet $url $fresh
      if ($LASTEXITCODE -ne 0) { Write-Host "  SKIP  ${name}: GitHub didn't hand over the new copy" -ForegroundColor Red; $trouble++; continue }

      $n = 1; $old = Join-Path $archive "$name-old"
      while (Test-Path $old) { $n++; $old = Join-Path $archive "$name-old-$n" }
      try { Move-Item -LiteralPath $path -Destination $old -ErrorAction Stop }
      catch {
        Write-Host "  SKIP  ${name}: a program is using the folder. Close it and run this again." -ForegroundColor Red
        Remove-Item -LiteralPath $fresh -Recurse -Force
        $trouble++; continue
      }
      Move-Item -LiteralPath $fresh -Destination $path
      Get-ChildItem $old -Force | Where-Object { $_.Name -like '.env*' -or $_.Name -eq 'data' } | Where-Object { -not (Test-Path (Join-Path $path $_.Name)) } |
        ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $path -Recurse }
      Write-Host "  done  $name" -ForegroundColor Green
    }
  }
  if ($trouble) { Write-Host "`n$trouble not switched. See the red lines above.`n" -ForegroundColor Red }
  else { Write-Host "`nALL DONE. The old folders are in $archive.`n" -ForegroundColor Green }
}
