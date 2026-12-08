# Audio and MP4 export

Install FFmpeg and verify with `ffmpeg -version`. After rendering a video without audio and preparing `soundtrack.wav`, combine them:

```bash
ffmpeg -y -i video_no_audio.mp4 -i soundtrack.wav -map 0:v:0 -map 1:a:0 -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -shortest final_short.mp4
```

Check dialogue intelligibility, music ducking, clipping, sync, and the full exported file before publishing.
