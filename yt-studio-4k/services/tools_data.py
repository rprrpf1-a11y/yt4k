from typing import Any, Dict, List, Optional


TOOL_CATEGORIES: List[Dict[str, Any]] = [
    {
        "id": "converter",
        "title": "Best Audio/Video Converter Tools",
        "desc": "MP4 & MP3 Conversion Toolkit",
        "count_label": "7 tools",
        "badge": "AV",
        "accent": "#8b5cf6",
        "tools": [
            {"slug": "mp4-to-mp3-converter", "id": "conv-mp4-mp3", "name": "MP4 to MP3 Converter", "desc": "Convert any local video file to 320k MP3", "kind": "convert", "action": "convert", "format": "mp3"},
            {"slug": "video-to-wav-flac", "id": "conv-wav-flac", "name": "Video to WAV / FLAC", "desc": "Extract lossless WAV or FLAC from local video", "kind": "convert", "action": "convert", "format": "flac"},
            {"slug": "video-to-gif-converter", "id": "conv-gif", "name": "Video to Animated GIF", "desc": "Turn a local video into a crisp looping GIF", "kind": "convert", "action": "gif", "format": "gif"},
            {"slug": "audio-format-converter", "id": "conv-audio", "name": "Audio Format Converter", "desc": "Convert between MP3, M4A, WAV, FLAC & OPUS", "kind": "convert", "action": "convert", "format": "m4a"},
            {"slug": "local-video-trimmer", "id": "conv-trim", "name": "Local Video / Audio Trimmer", "desc": "Cut a local file by start & end timestamps", "kind": "convert", "action": "trim", "format": "mp4"},
            {"slug": "mute-video-audio", "id": "conv-mute", "name": "Mute / Remove Video Audio", "desc": "Strip the audio track cleanly without re-encoding", "kind": "convert", "action": "mute", "format": "mp4"},
            {"slug": "video-resizer-compressor", "id": "conv-compress", "name": "Video Resizer & Compressor", "desc": "Shrink local video to 1080p, 720p, or 480p MP4", "kind": "convert", "action": "compress", "format": "mp4"},
        ],
    },
    {
        "id": "youtube",
        "title": "Best YouTube Tools",
        "desc": "Video, Audio Downloaders & Growth Toolkit",
        "count_label": "20 tools",
        "badge": "YT",
        "accent": "#ff2e4c",
        "tools": [
            {"slug": "4k-video-downloader", "id": "yt-4k", "name": "4K Video Downloader", "desc": "Download YouTube videos up to 2160p60 HDR", "kind": "url", "tab": "video", "placeholder": "Paste YouTube video URL (up to 4K)..."},
            {"slug": "youtube-shorts-downloader", "id": "yt-shorts", "name": "YouTube Shorts Downloader", "desc": "Save vertical Shorts instantly in HD MP4", "kind": "url", "tab": "video", "placeholder": "Paste YouTube Shorts URL..."},
            {"slug": "youtube-to-mp3", "id": "yt-mp3", "name": "YouTube to MP3 (320k)", "desc": "Extract crystal-clear 320 kbps MP3 audio", "kind": "url", "tab": "audio", "placeholder": "Paste YouTube URL for MP3..."},
            {"slug": "youtube-to-mp4", "id": "yt-mp4", "name": "YouTube to MP4", "desc": "Universal MP4 video stream with best audio", "kind": "url", "tab": "video", "placeholder": "Paste YouTube video URL..."},
            {"slug": "youtube-to-flac-wav", "id": "yt-lossless", "name": "YouTube to FLAC / WAV", "desc": "Uncompressed studio audio extraction", "kind": "url", "tab": "audio", "placeholder": "Paste YouTube URL for FLAC/WAV..."},
            {"slug": "youtube-video-clipper", "id": "yt-clip", "name": "Video Clipper / Trimmer", "desc": "Cut and download exact timestamp ranges", "kind": "url", "tab": "clip", "placeholder": "Paste YouTube URL to clip..."},
            {"slug": "youtube-to-gif", "id": "yt-gif", "name": "YouTube to GIF Maker", "desc": "Convert any segment into palette-optimized GIF", "kind": "url", "tab": "clip", "placeholder": "Paste YouTube URL for GIF..."},
            {"slug": "youtube-playlist-downloader", "id": "yt-playlist", "name": "Playlist Batch ZIP", "desc": "Bulk download playlist videos or audio as ZIP", "kind": "url", "tab": "playlist", "placeholder": "Paste YouTube playlist URL..."},
            {"slug": "youtube-thumbnail-downloader", "id": "yt-thumb", "name": "4K Thumbnail Downloader", "desc": "Grab MaxRes thumbnails in JPG, PNG, or WebP", "kind": "url", "tab": "thumbnails", "placeholder": "Paste YouTube URL for thumbnails..."},
            {"slug": "youtube-subtitle-downloader", "id": "yt-subs", "name": "Subtitle & SRT Downloader", "desc": "Download manual or auto captions in SRT/VTT", "kind": "url", "tab": "subtitles", "placeholder": "Paste YouTube URL for subtitles..."},
            {"slug": "youtube-transcript-extractor", "id": "yt-transcript", "name": "Transcript Text Extractor", "desc": "Extract clean readable text transcripts", "kind": "url", "tab": "subtitles", "placeholder": "Paste YouTube URL for transcript..."},
            {"slug": "youtube-chapter-extractor", "id": "yt-chapters", "name": "Chapter Extractor", "desc": "Inspect video chapters & quick-clip segments", "kind": "url", "tab": "clip", "placeholder": "Paste YouTube URL with chapters..."},
            {"slug": "youtube-stream-inspector", "id": "yt-streams", "name": "Pro Stream Inspector", "desc": "Download raw AV1, VP9 & Opus stream IDs", "kind": "url", "tab": "video", "placeholder": "Paste YouTube URL to inspect streams..."},
            {"slug": "youtube-title-scorer", "id": "yt-title-scorer", "name": "Title & Hook Scorer", "desc": "Check title length, truncation & CTR hooks", "kind": "growth", "widget": "titleScorer"},
            {"slug": "youtube-tag-formatter", "id": "yt-tag-builder", "name": "Tag & Keyword Formatter", "desc": "Clean, deduplicate & check 500-char tag limits", "kind": "growth", "widget": "tagFormatter"},
            {"slug": "youtube-description-builder", "id": "yt-desc-fmt", "name": "Description & Hashtag Builder", "desc": "Structure SEO descriptions with CTA & hashtags", "kind": "growth", "widget": "descBuilder"},
            {"slug": "youtube-chapter-builder", "id": "yt-chapter-gen", "name": "Timestamp Chapter Builder", "desc": "Format valid YouTube 00:00 chapter lists", "kind": "growth", "widget": "chapterBuilder"},
            {"slug": "youtube-embed-generator", "id": "yt-embed", "name": "YouTube Embed Generator", "desc": "Generate responsive iframe embed code", "kind": "growth", "widget": "embedGen"},
            {"slug": "youtube-revenue-estimator", "id": "yt-rev", "name": "RPM & Revenue Estimator", "desc": "Estimate ad revenue from views & RPM", "kind": "growth", "widget": "rpmCalc"},
            {"slug": "youtube-thumbnail-previewer", "id": "yt-contrast", "name": "Thumbnail Text Previewer", "desc": "Test overlay title readability at 16:9", "kind": "growth", "widget": "thumbPreview"},
        ],
    },
    {
        "id": "instagram",
        "title": "Best Instagram Tools",
        "desc": "Anonymous Reel, Video, Story & Image Download",
        "count_label": "11 tools",
        "badge": "IG",
        "accent": "#e1306c",
        "tools": [
            {"slug": "instagram-reels-downloader", "id": "ig-reel", "name": "Instagram Reels Downloader", "desc": "Download public Reels in HD MP4", "kind": "url", "tab": "video", "placeholder": "Paste Instagram Reel URL..."},
            {"slug": "instagram-video-downloader", "id": "ig-video", "name": "Instagram Video Downloader", "desc": "Save feed videos in original quality", "kind": "url", "tab": "video", "placeholder": "Paste Instagram video post URL..."},
            {"slug": "instagram-image-downloader", "id": "ig-photo", "name": "Instagram Image Downloader", "desc": "Extract post cover & media thumbnails", "kind": "url", "tab": "thumbnails", "placeholder": "Paste Instagram post URL..."},
            {"slug": "instagram-story-downloader", "id": "ig-story", "name": "Anonymous Story Downloader", "desc": "Save public Instagram stories & highlights", "kind": "url", "tab": "video", "placeholder": "Paste Instagram story/highlight URL..."},
            {"slug": "instagram-reel-to-mp3", "id": "ig-audio", "name": "Instagram Reel to MP3", "desc": "Extract trending Reel audio in MP3", "kind": "url", "tab": "audio", "placeholder": "Paste Instagram Reel URL for audio..."},
            {"slug": "instagram-long-video-downloader", "id": "ig-igtv", "name": "Long Video Downloader", "desc": "Download full-length Instagram videos", "kind": "url", "tab": "video", "placeholder": "Paste Instagram video URL..."},
            {"slug": "instagram-reel-clipper", "id": "ig-clip", "name": "Reel Segment Clipper", "desc": "Trim any part of an Instagram video", "kind": "url", "tab": "clip", "placeholder": "Paste Instagram URL to clip..."},
            {"slug": "instagram-bio-formatter", "id": "ig-bio", "name": "IG Bio Line-Break Formatter", "desc": "Preserve clean spacing & line breaks in bios", "kind": "growth", "widget": "igBio"},
            {"slug": "instagram-caption-styler", "id": "ig-hashtags", "name": "Caption & Hashtag Styler", "desc": "Format clean captions with hashtag blocks", "kind": "growth", "widget": "igCaption"},
            {"slug": "instagram-aspect-ratio-guide", "id": "ig-ratio", "name": "Aspect Ratio & Size Guide", "desc": "Exact pixel dimensions for Reels, Posts & Stories", "kind": "growth", "widget": "igRatio"},
            {"slug": "instagram-engagement-calculator", "id": "ig-engage", "name": "Engagement Rate Calculator", "desc": "Calculate engagement % from likes, comments & followers", "kind": "growth", "widget": "engageCalc"},
        ],
    },
    {
        "id": "facebook",
        "title": "Best Facebook Tools",
        "desc": "Reels & Video Downloaders",
        "count_label": "2 tools",
        "badge": "FB",
        "accent": "#1877f2",
        "tools": [
            {"slug": "facebook-video-downloader", "id": "fb-video", "name": "Facebook Video Downloader", "desc": "Download public Facebook videos in HD/SD MP4", "kind": "url", "tab": "video", "placeholder": "Paste Facebook video or fb.watch URL..."},
            {"slug": "facebook-reels-downloader", "id": "fb-reels", "name": "Facebook Reels Downloader", "desc": "Save Facebook Reels directly as MP4", "kind": "url", "tab": "video", "placeholder": "Paste Facebook Reel URL..."},
        ],
    },
    {
        "id": "linkedin",
        "title": "Best LinkedIn Tools",
        "desc": "Post & Growth Toolkit",
        "count_label": "2 tools",
        "badge": "IN",
        "accent": "#0a66c2",
        "tools": [
            {"slug": "linkedin-video-downloader", "id": "li-video", "name": "LinkedIn Video Downloader", "desc": "Download public LinkedIn post videos in MP4", "kind": "url", "tab": "video", "placeholder": "Paste LinkedIn post URL with video..."},
            {"slug": "linkedin-post-styler", "id": "li-formatter", "name": "LinkedIn Bold & Italic Post Styler", "desc": "Style Unicode bold/italic hooks & clean spacing", "kind": "growth", "widget": "liStyler"},
        ],
    },
    {
        "id": "twitter",
        "title": "Best Twitter (X) Tools",
        "desc": "Video Downloader & Growth",
        "count_label": "4 tools",
        "badge": "X",
        "accent": "#0f172a",
        "tools": [
            {"slug": "twitter-video-downloader", "id": "x-video", "name": "X / Twitter Video Downloader", "desc": "Download HD MP4 videos from X posts", "kind": "url", "tab": "video", "placeholder": "Paste x.com or twitter.com post URL..."},
            {"slug": "twitter-gif-downloader", "id": "x-gif", "name": "X / Twitter GIF Downloader", "desc": "Save looping post GIFs & short clips", "kind": "url", "tab": "clip", "placeholder": "Paste X post URL with GIF..."},
            {"slug": "twitter-audio-extractor", "id": "x-audio", "name": "X Post Audio Extractor", "desc": "Extract MP3 audio from X video posts", "kind": "url", "tab": "audio", "placeholder": "Paste X post URL for audio..."},
            {"slug": "twitter-thread-splitter", "id": "x-thread", "name": "X Thread Splitter & Counter", "desc": "Auto-split long text into 280-char numbered posts", "kind": "growth", "widget": "xThread"},
        ],
    },
    {
        "id": "pdf",
        "title": "Best PDF Tools",
        "desc": "Merge, Split, Compress & Convert PDFs",
        "count_label": "6 tools",
        "badge": "PDF",
        "accent": "#ef4444",
        "external_url": "https://rprpdf.onrender.com",
        "tools": [
            {"slug": "merge-pdf", "id": "pdf-merge", "name": "Merge PDF", "desc": "Combine multiple PDF files into one document", "kind": "external", "href": "https://rprpdf.onrender.com"},
            {"slug": "split-pdf", "id": "pdf-split", "name": "Split PDF", "desc": "Extract or separate pages from any PDF", "kind": "external", "href": "https://rprpdf.onrender.com"},
            {"slug": "compress-pdf", "id": "pdf-compress", "name": "Compress PDF", "desc": "Reduce PDF file size cleanly", "kind": "external", "href": "https://rprpdf.onrender.com"},
            {"slug": "pdf-to-image", "id": "pdf-to-img", "name": "PDF to JPG / PNG", "desc": "Convert PDF pages into crisp images", "kind": "external", "href": "https://rprpdf.onrender.com"},
            {"slug": "image-to-pdf", "id": "img-to-pdf", "name": "JPG / PNG to PDF", "desc": "Turn images into a clean PDF document", "kind": "external", "href": "https://rprpdf.onrender.com"},
            {"slug": "rprpdf-suite", "id": "pdf-suite", "name": "All PDF Tools", "desc": "Open the complete online PDF toolkit", "kind": "external", "href": "https://rprpdf.onrender.com"},
        ],
    },
    {
        "id": "text",
        "title": "Best Text Tools",
        "desc": "Word Counter, Case Converter & Text Utilities",
        "count_label": "6 tools",
        "badge": "TXT",
        "accent": "#0ea5e9",
        "tools": [
            {"slug": "word-character-counter", "id": "txt-count", "name": "Word & Character Counter", "desc": "Count words, characters, sentences & reading time", "kind": "growth", "widget": "wordCounter"},
            {"slug": "text-case-converter", "id": "txt-case", "name": "Case Converter", "desc": "Convert text to UPPERCASE, lowercase, or Title Case", "kind": "growth", "widget": "caseConv"},
            {"slug": "remove-duplicate-lines", "id": "txt-dedup", "name": "Remove Duplicate Lines", "desc": "Deduplicate & strip empty lines from lists", "kind": "growth", "widget": "dedupLines"},
            {"slug": "url-slug-generator", "id": "txt-slug", "name": "URL Slug Generator", "desc": "Convert titles into clean SEO-friendly URL slugs", "kind": "growth", "widget": "slugGen"},
            {"slug": "find-and-replace-text", "id": "txt-replace", "name": "Find & Replace Text", "desc": "Replace words or phrases across large text blocks", "kind": "growth", "widget": "findReplace"},
            {"slug": "text-line-sorter", "id": "txt-sort", "name": "Text Line Sorter", "desc": "Sort lines alphabetically (A–Z or Z–A)", "kind": "growth", "widget": "sortLines"},
        ],
    },
    {
        "id": "image",
        "title": "Best Image Tools",
        "desc": "Compress, Resize, Crop & Convert Images",
        "count_label": "6 tools",
        "badge": "IMG",
        "accent": "#10b981",
        "tools": [
            {"slug": "image-format-converter", "id": "img-convert", "name": "Image Format Converter", "desc": "Convert JPG, PNG, WebP, BMP & ICO instantly", "kind": "image", "action": "convert", "format": "webp"},
            {"slug": "image-compressor", "id": "img-compress", "name": "Image Compressor", "desc": "Shrink JPG & WebP file size with quality control", "kind": "image", "action": "compress", "format": "webp"},
            {"slug": "image-resizer", "id": "img-resize", "name": "Image Resizer", "desc": "Resize images to exact width keeping aspect ratio", "kind": "image", "action": "resize", "format": "png"},
            {"slug": "image-aspect-cropper", "id": "img-crop", "name": "Aspect Ratio Cropper", "desc": "Center-crop images to 16:9, 9:16, 1:1, or 4:5", "kind": "image", "action": "crop", "format": "jpg"},
            {"slug": "image-rotate-flip", "id": "img-transform", "name": "Rotate & Flip Image", "desc": "Rotate 90°/180°/270° or mirror horizontally/vertically", "kind": "image", "action": "transform", "format": "png"},
            {"slug": "image-filters", "id": "img-filter", "name": "Grayscale & Blur Filters", "desc": "Apply grayscale, blur, or sharpen effects", "kind": "image", "action": "filter", "format": "png"},
        ],
    },
]


def get_tool_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    for cat in TOOL_CATEGORIES:
        for tool in cat["tools"]:
            if tool["slug"] == slug:
                return {**tool, "category": cat}
    return None


def get_all_tool_slugs() -> List[str]:
    return [t["slug"] for c in TOOL_CATEGORIES for t in c["tools"]]


def build_tool_guide(tool: Dict[str, Any]) -> Dict[str, Any]:
    """Generate rich, structured editorial tutorial content for any tool landing page."""
    name = tool["name"]
    kind = tool["kind"]
    cat_title = tool["category"]["title"]

    if kind == "external":
        steps = [
            f"Click Open {name} above to launch our online PDF toolkit.",
            "Upload your PDF or image files directly inside the web workspace.",
            "Run the operation and download your processed document immediately.",
        ]
        highlights = [
            "Dedicated online PDF workspace for fast document processing",
            "Supports Merge, Split, Compress, PDF-to-Image, and Image-to-PDF",
            "Works directly in desktop and mobile browsers",
        ]
    elif kind == "url":
        steps = [
            f"Copy the public link from the source platform that you want to open with {name}.",
            "Paste the URL into the input box above and click Analyze to inspect available formats and metadata.",
            "Choose your preferred quality (up to 4K 2160p60 where available) or output format and click Download to stream directly to your device.",
        ]
        highlights = [
            "Zero-wait direct browser streaming for video, audio, and clipped segments",
            "Supports high-definition 1080p, 2K, and 4K UHD streams via FFmpeg muxing",
            "Works across desktop and mobile browsers with Light & Night theme options",
        ]
    elif kind == "convert":
        steps = [
            f"Click Launch {name} above and select a local video or audio file from your device.",
            "Choose your desired output format, bitrate, resolution, or timestamp range.",
            "Click Convert & Download to process the file with FFmpeg and save the result immediately.",
        ]
        highlights = [
            "Powered by FFmpeg for fast, studio-grade audio and video processing",
            "Supports MP3, M4A, FLAC, WAV, OPUS, MP4, and palette-optimized GIF output",
            "Temporary upload files are automatically removed immediately after conversion",
        ]
    elif kind == "image":
        steps = [
            f"Click Launch {name} above and select a JPG, PNG, WebP, or BMP image from your device.",
            "Choose your target format, quality, dimensions, aspect ratio, or filter.",
            "Click Process & Download to transform the image in memory and save it immediately.",
        ]
        highlights = [
            "Fast in-memory image processing with high-quality LANCZOS resampling",
            "Supports JPG, PNG, WebP, BMP, and ICO output formats",
            "Images are processed transiently in memory without permanent storage",
        ]
    else:
        steps = [
            f"Click Open {name} above to launch the interactive creator workspace.",
            "Enter your text, metrics, tags, or post draft into the live editor.",
            "Copy the formatted output or scoring insight in one click and paste it into your publishing workflow.",
        ]
        highlights = [
            "100% browser-based creator utility with instant real-time calculation and formatting",
            "Designed to save time on SEO metadata, character limits, and post readability",
            "Free to use alongside our full media and conversion toolkit",
        ]

    return {
        "intro": f"{name} is part of YT4K Studio's {cat_title}. {tool['desc']}.",
        "steps": steps,
        "highlights": highlights,
        "faqs": [
            {
                "q": f"Is {name} free to use?",
                "a": f"Yes, {name} is free to use directly in your browser with no account signup required.",
            },
            {
                "q": "Do I need to install extra software?",
                "a": "No extra browser extensions or desktop apps are required—everything runs directly through the web interface.",
            },
        ],
    }
