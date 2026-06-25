# Thumbnail Appender for YouTube Shorts

Append a custom thumbnail image to the end of a video so you can select it as the cover frame when uploading a YouTube Short.

YouTube Shorts usually does not let you upload a separate thumbnail image. A practical workaround is to add the thumbnail as a short still frame at the end of the video, then pick that frame during upload or in YouTube Studio.

## Requirements

- [Python 3.8+](https://www.python.org/downloads/)
- [ffmpeg](https://ffmpeg.org/download.html) (must be available on your `PATH`)

Check ffmpeg:

```bash
ffmpeg -version
```

## Project layout

```
thumbnail/
├── append_thumbnail.py   # Main script
├── input/                # Drop one video + one image here
├── output/               # Generated video is written here
└── README.md
```

The script is **folder-based**, not filename-based. Put exactly one video and one image in `input/`. Filenames do not matter.

## Quick start

1. Copy your video and thumbnail image into `input/`.
2. Run:

```bash
python append_thumbnail.py
```

3. Find the result in `output/`. The output name is based on the input video name, with `_with_thumbnail` added before the extension.

Example:

- Input video: `input/my_short.mp4`
- Input image: `input/cover.png`
- Output: `output/my_short_with_thumbnail.mp4`

## Supported file types

| Type  | Extensions |
|-------|------------|
| Video | `.mp4`, `.mov`, `.mkv`, `.webm`, `.m4v`, `.avi` |
| Image | `.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp` |

If more than one video or image is found in `input/`, the script stops with an error.

## Options

```bash
python append_thumbnail.py --duration 0.3
python append_thumbnail.py --input-dir ./input --output-dir ./output
python append_thumbnail.py --suffix "_with_thumbnail"
```

| Flag | Default | Description |
|------|---------|-------------|
| `--input-dir` | `./input` | Folder with the source video and image |
| `--output-dir` | `./output` | Folder for the processed video |
| `--duration` | `0.3` | How long the thumbnail appears at the end (seconds) |
| `--suffix` | `_with_thumbnail` | Suffix added to the output filename |

## Uploading to YouTube Shorts

1. Upload the file from `output/`.
2. When choosing a thumbnail, scrub to the very end of the video.
3. Select the frame that shows your custom thumbnail.

The thumbnail segment is only 0.3 seconds by default, so it stays out of the way of the main content but is still easy to pick.

## How it works

The script:

1. Detects the single video and image in `input/`
2. Reads the video resolution, frame rate, and audio settings with `ffprobe`
3. Scales the image to match the video frame
4. Appends a short still segment (default 0.3s) with silent audio at the end
5. Writes the final file to `output/`

## Troubleshooting

**`ffmpeg was not found on PATH`**

Install ffmpeg and make sure it is available from your terminal.

**`No video found in input`** or **`No image found in input`**

Add one supported video file and one supported image file to `input/`.

**`Expected one video in input, found 2`**

Remove extra files from `input/` so only one video and one image remain.

**Video has no audio**

The current script expects the source video to include an audio track. Videos without audio are not supported yet.