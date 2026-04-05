# FFmpeg Installation Script for Windows
Write-Host "Installing FFmpeg for video compression..."

# Check if winget is available
if (Get-Command winget -ErrorAction SilentlyContinue) {
    Write-Host "Using winget to install FFmpeg..."
    winget install Gyan.FFmpeg
} else {
    Write-Host "Downloading FFmpeg manually..."
    
    # Create temp directory
    $tempDir = "C:\temp\ffmpeg"
    New-Item -ItemType Directory -Path $tempDir -Force | Out-Null
    
    # Download FFmpeg
    $url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
    $output = "$tempDir\ffmpeg.zip"
    
    try {
        Invoke-WebRequest -Uri $url -OutFile $output
        Write-Host "FFmpeg downloaded successfully"
        
        # Extract
        Expand-Archive -Path $output -DestinationPath "C:\ffmpeg" -Force
        Write-Host "FFmpeg extracted to C:\ffmpeg"
        
        # Add to PATH
        $currentPath = [Environment]::GetEnvironmentVariable("PATH", "User")
        $newPath = $currentPath + ";C:\ffmpeg\bin"
        [Environment]::SetEnvironmentVariable("PATH", $newPath, "User")
        Write-Host "FFmpeg added to PATH"
        
        # Clean up
        Remove-Item -Path $tempDir -Recurse -Force
        Write-Host "Installation completed! Please restart your terminal."
        
    } catch {
        Write-Host "Error downloading FFmpeg: $_"
        Write-Host "Please download manually from: https://ffmpeg.org/download.html"
    }
}
