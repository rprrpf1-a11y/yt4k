(() => {
  const svg = (inner, size = 19, extra = "") =>
    `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" ${extra}>${inner}</svg>`;

  window.YT4K_UI_ICONS = {
    moon: svg('<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" fill="currentColor" fill-opacity="0.15"/>', 14),
    sun: svg('<circle cx="12" cy="12" r="4" fill="currentColor" fill-opacity="0.2"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>', 14),
  };

  window.YT4K_CAT_ICONS = {
    converter: svg('<rect x="3" y="4" width="18" height="16" rx="4" fill="currentColor" fill-opacity="0.14" stroke="none"/><path d="M17 3l4 4-4 4"/><path d="M3 11V9a2 2 0 0 1 2-2h16"/><path d="M7 21l-4-4 4-4"/><path d="M21 13v2a2 2 0 0 1-2 2H3"/>', 19),
    youtube: `<svg width="19" height="19" viewBox="0 0 24 24" fill="currentColor"><path d="M21.58 7.19a2.75 2.75 0 0 0-1.94-1.95C17.93 4.75 12 4.75 12 4.75s-5.93 0-7.64.49A2.75 2.75 0 0 0 2.42 7.2 28.7 28.7 0 0 0 2 12a28.7 28.7 0 0 0 .42 4.81 2.75 2.75 0 0 0 1.94 1.95c1.71.49 7.64.49 7.64.49s5.93 0 7.64-.49a2.75 2.75 0 0 0 1.94-1.95A28.7 28.7 0 0 0 22 12a28.7 28.7 0 0 0-.42-4.81zM10 15V9l5.2 3L10 15z"/></svg>`,
    instagram: svg('<rect x="2" y="2" width="20" height="20" rx="5" fill="currentColor" fill-opacity="0.16"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/>', 19),
    facebook: `<svg width="19" height="19" viewBox="0 0 24 24" fill="currentColor"><path d="M14 13.5h2.5l1-4H14v-2c0-1.03 0-2 2-2h1.5V2.14c-.326-.043-1.557-.14-2.857-.14C11.928 2 10 3.657 10 6.7v2.8H7v4h3V22h4v-8.5z"/></svg>`,
    linkedin: `<svg width="19" height="19" viewBox="0 0 24 24" fill="currentColor"><path d="M6.94 5a2 2 0 1 1-4-.002 2 2 0 0 1 4 .002zM7 8.48H3V21h4V8.48zm6.32 0H9.34V21h3.94v-6.57c0-3.66 4.77-4 4.77 0V21H22v-7.93c0-6.17-7.06-5.94-8.72-2.91l.04-1.68z"/></svg>`,
    twitter: `<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>`,
    pdf: svg('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" fill="currentColor" fill-opacity="0.16"/><polyline points="14 2 14 8 20 8"/><path d="M9 15h1.5a1.5 1.5 0 0 0 0-3H9v5"/><path d="M15 12v5"/>', 19),
    text: svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.14" stroke="none"/><path d="M5 7V4h14v3"/><path d="M9 20h6"/><path d="M12 4v16"/>', 19),
    image: svg('<rect x="3" y="3" width="18" height="18" rx="3" fill="currentColor" fill-opacity="0.16"/><circle cx="8.5" cy="8.5" r="1.5" fill="currentColor"/><path d="M21 15l-5-5L5 21"/>', 19),
  };

  const TOOL_MAP = {
    // 1. Converter (7)
    "conv-mp4-mp3": svg('<circle cx="6" cy="18" r="3" fill="currentColor" fill-opacity="0.22"/><circle cx="18" cy="16" r="3" fill="currentColor" fill-opacity="0.22"/><path d="M9 18V5l12-2v13"/>'),
    "conv-wav-flac": svg('<rect x="2" y="4" width="20" height="16" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M2 12h2l2-5 3 10 3-14 3 14 3-10 2 5h2"/>'),
    "conv-gif": svg('<rect x="2" y="5" width="20" height="14" rx="3" fill="currentColor" fill-opacity="0.16"/><path d="M8 10v4M12 10v4M16 10h-2v4h2"/>'),
    "conv-audio": svg('<circle cx="12" cy="12" r="9" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M17 3l4 4-4 4"/><path d="M3 11V9a2 2 0 0 1 2-2h16"/><path d="M7 21l-4-4 4-4"/><path d="M21 13v2a2 2 0 0 1-2 2H3"/>'),
    "conv-trim": svg('<circle cx="6" cy="6" r="3" fill="currentColor" fill-opacity="0.2"/><circle cx="6" cy="18" r="3" fill="currentColor" fill-opacity="0.2"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/>'),
    "conv-mute": svg('<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" fill="currentColor" fill-opacity="0.2"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/>'),
    "conv-compress": svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/>'),

    // 2. YouTube (20)
    "yt-4k": svg('<rect x="2" y="4" width="20" height="14" rx="3" fill="currentColor" fill-opacity="0.16"/><path d="M7 9v4M9.5 9v4M7 11h2.5M14 9v4M17 9l-2.5 2 2.5 2"/><path d="M8 21h8"/>'),
    "yt-shorts": svg('<rect x="7" y="2" width="10" height="20" rx="2.5" fill="currentColor" fill-opacity="0.16"/><polygon points="11 9.5 15.5 12 11 14.5 11 9.5" fill="currentColor"/>'),
    "yt-mp3": svg('<circle cx="6" cy="18" r="3" fill="currentColor" fill-opacity="0.22"/><circle cx="18" cy="16" r="3" fill="currentColor" fill-opacity="0.22"/><path d="M9 18V5l12-2v13"/>'),
    "yt-mp4": svg('<rect x="3" y="4" width="18" height="16" rx="3" fill="currentColor" fill-opacity="0.14"/><polygon points="10 8.5 16 12 10 15.5 10 8.5" fill="currentColor"/>'),
    "yt-lossless": svg('<rect x="2" y="4" width="20" height="16" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M3 12h3l2-6 4 12 4-12 2 6h3"/>'),
    "yt-clip": svg('<circle cx="6" cy="6" r="3" fill="currentColor" fill-opacity="0.2"/><circle cx="6" cy="18" r="3" fill="currentColor" fill-opacity="0.2"/><line x1="20" y1="4" x2="8.12" y2="15.88"/><line x1="14.47" y1="14.48" x2="20" y2="20"/>'),
    "yt-gif": svg('<rect x="2" y="5" width="20" height="14" rx="3" fill="currentColor" fill-opacity="0.16"/><circle cx="8" cy="12" r="2"/><path d="M14 10v4M18 10h-2v4"/>'),
    "yt-playlist": svg('<rect x="3" y="4" width="18" height="16" rx="3" fill="currentColor" fill-opacity="0.12" stroke="none"/><line x1="9" y1="7" x2="20" y2="7"/><line x1="9" y1="12" x2="20" y2="12"/><line x1="9" y1="17" x2="20" y2="17"/><circle cx="5" cy="7" r="1" fill="currentColor"/><circle cx="5" cy="12" r="1" fill="currentColor"/><circle cx="5" cy="17" r="1" fill="currentColor"/>'),
    "yt-thumb": svg('<rect x="3" y="4" width="18" height="16" rx="3" fill="currentColor" fill-opacity="0.16"/><circle cx="8.5" cy="9.5" r="1.5" fill="currentColor"/><path d="M21 15l-5-5L5 20"/>'),
    "yt-subs": svg('<rect x="2" y="5" width="20" height="14" rx="3" fill="currentColor" fill-opacity="0.16"/><path d="M7 11h4M13 11h4M7 15h7"/>'),
    "yt-transcript": svg('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" fill="currentColor" fill-opacity="0.16"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="14" y2="17"/>'),
    "yt-chapters": svg('<circle cx="12" cy="12" r="9" fill="currentColor" fill-opacity="0.16"/><polyline points="12 7 12 12 15.5 14"/>'),
    "yt-streams": svg('<rect x="2" y="3" width="20" height="18" rx="4" fill="currentColor" fill-opacity="0.1" stroke="none"/><line x1="5" y1="20" x2="5" y2="14"/><line x1="5" y1="10" x2="5" y2="4"/><line x1="12" y1="20" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="4"/><line x1="19" y1="20" x2="19" y2="15"/><line x1="19" y1="11" x2="19" y2="4"/><line x1="3" y1="14" x2="7" y2="14"/><line x1="10" y1="8" x2="14" y2="8"/><line x1="17" y1="15" x2="21" y2="15"/>'),
    "yt-title-scorer": svg('<path d="M12 2l2.6 5.3 5.9.9-4.2 4.1 1 5.8L12 15.4 6.7 18.1l1-5.8L3.5 8.2l5.9-.9z" fill="currentColor" fill-opacity="0.22"/>'),
    "yt-tag-builder": svg('<path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z" fill="currentColor" fill-opacity="0.18"/><circle cx="7" cy="7" r="1.5" fill="currentColor"/>'),
    "yt-desc-fmt": svg('<path d="M17 3a2.83 2.83 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z" fill="currentColor" fill-opacity="0.18"/>'),
    "yt-chapter-gen": svg('<circle cx="12" cy="12" r="9.5" fill="currentColor" fill-opacity="0.16"/><polyline points="12 6.5 12 12 16 14"/>'),
    "yt-embed": svg('<rect x="2" y="4" width="20" height="16" rx="4" fill="currentColor" fill-opacity="0.14" stroke="none"/><polyline points="16 17 21 12 16 7"/><polyline points="8 7 3 12 8 17"/><line x1="13" y1="6" x2="11" y2="18"/>'),
    "yt-rev": svg('<circle cx="12" cy="12" r="9.5" fill="currentColor" fill-opacity="0.14"/><path d="M12 6.5v11M15 9.2c0-1.1-1.3-2-3-2s-3 .9-3 2 1.3 1.8 3 2 3 .9 3 2.1-1.3 2-3 2-3-.9-3-2"/>'),
    "yt-contrast": svg('<path d="M2 12s3.8-7 10-7 10 7 10 7-3.8 7-10 7-10-7-10-7z" fill="currentColor" fill-opacity="0.16"/><circle cx="12" cy="12" r="3" fill="currentColor" fill-opacity="0.25"/>'),

    // 3. Instagram (11)
    "ig-reel": svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.16"/><path d="M3 8h18M8 3l2 5M14 3l2 5"/><polygon points="10 11.5 15 14.5 10 17.5 10 11.5" fill="currentColor"/>'),
    "ig-video": svg('<rect x="2" y="5" width="14" height="14" rx="3" fill="currentColor" fill-opacity="0.16"/><polygon points="22 7 16 11 16 13 22 17 22 7" fill="currentColor" fill-opacity="0.22"/>'),
    "ig-photo": svg('<rect x="3" y="3" width="18" height="18" rx="3" fill="currentColor" fill-opacity="0.16"/><circle cx="8.5" cy="8.5" r="1.5" fill="currentColor"/><path d="M21 15l-5-5L5 21"/>'),
    "ig-story": svg('<circle cx="12" cy="12" r="9" fill="currentColor" fill-opacity="0.14" stroke-dasharray="4 3"/><polygon points="10 9 15.5 12 10 15 10 9" fill="currentColor"/>'),
    "ig-audio": svg('<circle cx="6" cy="18" r="3" fill="currentColor" fill-opacity="0.22"/><circle cx="18" cy="16" r="3" fill="currentColor" fill-opacity="0.22"/><path d="M9 18V5l12-2v13"/>'),
    "ig-igtv": svg('<rect x="2" y="6" width="20" height="14" rx="3" fill="currentColor" fill-opacity="0.16"/><polyline points="17 2 12 6 7 2"/>'),
    "ig-clip": svg('<circle cx="6" cy="6" r="3" fill="currentColor" fill-opacity="0.2"/><circle cx="6" cy="18" r="3" fill="currentColor" fill-opacity="0.2"/><line x1="20" y1="4" x2="8.12" y2="15.88"/>'),
    "ig-bio": svg('<circle cx="12" cy="7.5" r="3.5" fill="currentColor" fill-opacity="0.2"/><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" fill="currentColor" fill-opacity="0.12"/>'),
    "ig-hashtags": svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/><line x1="10" y1="3" x2="8" y2="21"/><line x1="16" y1="3" x2="14" y2="21"/>'),
    "ig-ratio": svg('<rect x="3" y="5" width="18" height="14" rx="3" fill="currentColor" fill-opacity="0.16"/><path d="M7 9h4v4"/>'),
    "ig-engage": svg('<path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78L12 21.23l8.84-8.84a5.5 5.5 0 0 0 0-7.78z" fill="currentColor" fill-opacity="0.22"/>'),

    // 4. Facebook (2), 5. LinkedIn (2), 6. Twitter (4)
    "fb-video": svg('<rect x="2" y="4" width="20" height="16" rx="3" fill="currentColor" fill-opacity="0.16"/><polygon points="10 8.5 16 12 10 15.5 10 8.5" fill="currentColor"/>'),
    "fb-reels": svg('<rect x="6" y="2" width="12" height="20" rx="3" fill="currentColor" fill-opacity="0.16"/><polygon points="10.5 9 15.5 12 10.5 15 10.5 9" fill="currentColor"/>'),
    "li-video": svg('<rect x="2" y="4" width="20" height="16" rx="3" fill="currentColor" fill-opacity="0.16"/><polygon points="10 8.5 16 12 10 15.5 10 8.5" fill="currentColor"/>'),
    "li-formatter": svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M7 5h6.5a3.5 3.5 0 0 1 0 7H7z" fill="currentColor" fill-opacity="0.18"/><path d="M7 12h7.5a3.5 3.5 0 0 1 0 7H7z" fill="currentColor" fill-opacity="0.18"/>'),
    "x-video": svg('<rect x="2" y="4" width="20" height="16" rx="3" fill="currentColor" fill-opacity="0.16"/><polygon points="10 8.5 16 12 10 15.5 10 8.5" fill="currentColor"/>'),
    "x-gif": svg('<rect x="2" y="5" width="20" height="14" rx="3" fill="currentColor" fill-opacity="0.16"/><path d="M8 10v4M12 10v4M16 10h-2v4h2"/>'),
    "x-audio": svg('<circle cx="6" cy="18" r="3" fill="currentColor" fill-opacity="0.22"/><circle cx="18" cy="16" r="3" fill="currentColor" fill-opacity="0.22"/><path d="M9 18V5l12-2v13"/>'),
    "x-thread": svg('<circle cx="6" cy="6" r="2.5" fill="currentColor" fill-opacity="0.22"/><circle cx="18" cy="6" r="2.5" fill="currentColor" fill-opacity="0.22"/><circle cx="6" cy="18" r="2.5" fill="currentColor" fill-opacity="0.22"/><line x1="6" y1="8.5" x2="6" y2="15.5"/><path d="M18 8.5a7 7 0 0 1-9.5 7"/>'),

    // 7. PDF (6)
    "pdf-merge": svg('<rect x="3" y="3" width="18" height="18" rx="3" fill="currentColor" fill-opacity="0.14"/><path d="M8 8h8M8 12h8M8 16h5"/>'),
    "pdf-split": svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M16 3h5v5"/><path d="M8 3H3v5"/><path d="M12 21v-8a4 4 0 0 0-1.2-2.8L3 3"/><path d="M13 11l8-8"/>'),
    "pdf-compress": svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/>'),
    "pdf-to-img": svg('<rect x="3" y="3" width="18" height="18" rx="3" fill="currentColor" fill-opacity="0.16"/><circle cx="8.5" cy="8.5" r="1.5" fill="currentColor"/><path d="M21 15l-5-5L5 21"/>'),
    "img-to-pdf": svg('<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" fill="currentColor" fill-opacity="0.16"/><polyline points="14 2 14 8 20 8"/><path d="M8 16l3-3 2 2 3-3"/>'),
    "pdf-suite": svg('<rect x="3" y="3" width="7" height="7" rx="2" fill="currentColor" fill-opacity="0.2"/><rect x="14" y="3" width="7" height="7" rx="2" fill="currentColor" fill-opacity="0.2"/><rect x="3" y="14" width="7" height="7" rx="2" fill="currentColor" fill-opacity="0.2"/><rect x="14" y="14" width="7" height="7" rx="2" fill="currentColor" fill-opacity="0.2"/>'),

    // 8. Text (6)
    "txt-count": svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/><line x1="10" y1="4" x2="8" y2="20"/><line x1="16" y1="4" x2="14" y2="20"/>'),
    "txt-case": svg('<rect x="2" y="4" width="20" height="16" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M3 18l4-11 4 11"/><path d="M4.5 14.5h5"/><circle cx="17" cy="15" r="3" fill="currentColor" fill-opacity="0.18"/><path d="M20 12v6"/>'),
    "txt-dedup": svg('<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" fill="currentColor" fill-opacity="0.18"/>'),
    "txt-slug": svg('<rect x="2" y="4" width="20" height="16" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"/><path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"/>'),
    "txt-replace": svg('<circle cx="11" cy="11" r="7" fill="currentColor" fill-opacity="0.16"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>'),
    "txt-sort": svg('<rect x="2" y="3" width="20" height="18" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M12 6h8M12 10h6M12 14h4"/><path d="M4 17l3 3 3-3M7 18V5"/>'),

    // 9. Image (6)
    "img-convert": svg('<rect x="3" y="4" width="18" height="16" rx="4" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M17 3l4 4-4 4"/><path d="M3 11V9a2 2 0 0 1 2-2h16"/><path d="M7 21l-4-4 4-4"/><path d="M21 13v2a2 2 0 0 1-2 2H3"/>'),
    "img-compress": svg('<rect x="3" y="3" width="18" height="18" rx="4" fill="currentColor" fill-opacity="0.14" stroke="none"/><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/>'),
    "img-resize": svg('<rect x="3" y="3" width="18" height="18" rx="3" fill="currentColor" fill-opacity="0.14"/><polyline points="14 6 18 6 18 10"/><polyline points="10 18 6 18 6 14"/><line x1="18" y1="6" x2="6" y2="18"/>'),
    "img-crop": svg('<rect x="4" y="4" width="16" height="16" rx="3" fill="currentColor" fill-opacity="0.12" stroke="none"/><path d="M6.13 1L6 16a2 2 0 0 0 2 2h15"/><path d="M1 6.13L16 6a2 2 0 0 1 2 2v15"/>'),
    "img-transform": svg('<circle cx="12" cy="12" r="9" fill="currentColor" fill-opacity="0.12" stroke="none"/><polyline points="22 4 22 10 16 10"/><path d="M19.5 14.5a8.5 8.5 0 1 1-2-8.5L22 10"/>'),
    "img-filter": svg('<circle cx="12" cy="12" r="9" fill="currentColor" fill-opacity="0.16"/><path d="M12 3v18"/><path d="M12 8l6-3M12 13l7-3.5M12 18l5-2.5"/>'),
  };

  window.YT4K_GET_TOOL_ICON = (tool) => {
    return TOOL_MAP[tool?.id] || svg('<rect x="3" y="3" width="18" height="18" rx="3" fill="currentColor" fill-opacity="0.16"/><circle cx="12" cy="12" r="4"/>');
  };
})();
