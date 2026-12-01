(() => {
  const state = {
    media: null,
    clipMode: "clip",
    jobs: [],
    autoSavedIds: new Set(),
    pollTimer: null,
  };

  const $ = (id) => document.getElementById(id);

  const urlInput = $("urlInput");
  const analyzeForm = $("analyzeForm");
  const analyzeBtn = $("analyzeBtn");
  const pasteBtn = $("pasteBtn");
  const clearBtn = $("clearBtn");
  const errorBanner = $("errorBanner");
  const mediaWorkspace = $("mediaWorkspace");
  const videoSummaryCard = $("videoSummaryCard");

  function esc(str) {
    const d = document.createElement("div");
    d.textContent = str ?? "";
    return d.innerHTML;
  }

  function fmtSec(sec) {
    const total = Math.max(0, Math.round(sec || 0));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    return `${m}:${String(s).padStart(2, "0")}`;
  }

  function parseSec(val) {
    const str = String(val || "0").trim();
    if (!str.includes(":")) return Math.max(0, parseFloat(str) || 0);
    const parts = str.split(":").map((n) => parseFloat(n) || 0);
    if (parts.length === 2) return parts[0] * 60 + parts[1];
    if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
    return 0;
  }

  function initMediaWorkspace() {
    if (!analyzeForm || !urlInput) return;

    function showError(msg) {
      $("errorText").textContent = msg || "An error occurred.";
      errorBanner.classList.remove("hidden");
    }

    function hideError() {
      errorBanner.classList.add("hidden");
    }

    function triggerInstantDownload(downloadUrl, btn) {
      hideError();
      const a = document.createElement("a");
      a.href = downloadUrl;
      a.setAttribute("download", "");
      document.body.appendChild(a);
      a.click();
      a.remove();

      showToast("Starting download in your browser...");
      if (btn) {
        const orig = btn.textContent;
        btn.textContent = "Downloading...";
        btn.disabled = true;
        setTimeout(() => {
          btn.textContent = orig;
          btn.disabled = false;
        }, 1500);
      }
    }

    function setLoading(loading) {
      analyzeBtn.disabled = loading;
      analyzeBtn.querySelector(".btn-label").textContent = loading ? "Analyzing..." : "Analyze";
      analyzeBtn.querySelector(".spinner").classList.toggle("hidden", !loading);
    }

    urlInput.addEventListener("input", () => {
      clearBtn.classList.toggle("hidden", !urlInput.value.trim());
    });

    clearBtn.addEventListener("click", () => {
      urlInput.value = "";
      clearBtn.classList.add("hidden");
      urlInput.focus();
    });

    pasteBtn.addEventListener("click", async () => {
      try {
        const text = await navigator.clipboard.readText();
        if (text) {
          urlInput.value = text.trim();
          clearBtn.classList.remove("hidden");
        }
      } catch {
        showError("Clipboard permission denied — please paste with Ctrl+V.");
      }
    });

    $("scrollQueueBtn")?.addEventListener("click", () => {
      $("queueSection").scrollIntoView({ behavior: "smooth" });
    });

    // Tabs switching
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    function switchTab(tabName) {
      document.querySelectorAll(".tab-btn").forEach((b) => {
        b.classList.toggle("active", b.dataset.tab === tabName);
      });
      document.querySelectorAll(".tab-panel").forEach((p) => {
        p.classList.toggle("active", p.id === `tab-${tabName}`);
      });
    }

    // Analyze URL
    analyzeForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      await analyzeUrl(false);
    });

    $("switchToPlaylistBtn").addEventListener("click", async () => {
      await analyzeUrl(true);
    });

    async function analyzeUrl(forcePlaylist) {
    const url = urlInput.value.trim();
    if (!url) return;
    hideError();
    setLoading(true);
    try {
      const res = await fetch("/api/info", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url,
          force_playlist: forcePlaylist,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        showError(data.error || "Failed to analyze link.");
        return;
      }

      state.media = data;
      renderMediaWorkspace(data);
    } catch (err) {
      showError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function renderMediaWorkspace(data) {
    mediaWorkspace.classList.remove("hidden");
    const playlistTabBtn = $("playlistTabBtn");

    if (data.type === "playlist") {
      videoSummaryCard.classList.add("hidden");
      document.querySelectorAll(".tab-btn").forEach((b) => {
        b.classList.toggle("hidden", b.dataset.tab !== "playlist");
      });
      playlistTabBtn.classList.remove("hidden");
      renderPlaylist(data);
      switchTab("playlist");
      return;
    }

    // Single video
    document.querySelectorAll(".tab-btn").forEach((b) => {
      b.classList.toggle("hidden", b.dataset.tab === "playlist");
    });
    videoSummaryCard.classList.remove("hidden");

    $("summaryThumb").src = data.thumbnail || "";
    $("summaryDuration").textContent = data.is_live ? "LIVE" : (data.duration_str || "0:00");
    const has4k = (data.presets || []).some((p) => p.height >= 2160);
    $("summary4kChip").classList.toggle("hidden", !has4k);
    $("summaryChannel").textContent = data.channel || "YouTube";
    $("summaryDate").textContent = data.upload_date ? `• ${data.upload_date}` : "";
    const fmtViews = (n) => {
      if (!n) return "";
      if (n >= 1e9) return `• ${(n / 1e9).toFixed(1)}B views`;
      if (n >= 1e6) return `• ${(n / 1e6).toFixed(1)}M views`;
      if (n >= 1e3) return `• ${(n / 1e3).toFixed(1)}K views`;
      return `• ${n} views`;
    };
    $("summaryViews").textContent = fmtViews(Number(data.view_count || 0));
    $("summaryTitle").textContent = data.title || "YouTube Video";
    $("openOriginalLink").href = data.webpage_url;
    $("switchToPlaylistBtn").classList.toggle("hidden", !data.has_playlist);

    renderVideoPresets(data);
    renderRawStreams(data);
    renderClipperDefaults(data);
    renderSubtitles(data);
    renderThumbnailsAndMeta(data);
    const defaultTab = window.YT4K_DEFAULT_TAB || "video";
    const tabBtn = document.querySelector(`.tab-btn[data-tab="${defaultTab}"]`);
    switchTab(tabBtn && !tabBtn.classList.contains("hidden") ? defaultTab : "video");
  }

  // TAB 1: Video Presets
  function renderVideoPresets(data) {
    const grid = $("presetsGrid");
    const presets = data.presets || [];
    if (!presets.length) {
      grid.innerHTML = `<div class="empty-note">No downloadable video presets found.</div>`;
      return;
    }

    grid.innerHTML = presets.map((p) => {
      const parts = [p.resolution];
      if (p.max_fps >= 50) parts.push(`${p.max_fps}fps`);
      if (p.codecs && p.codecs.length) parts.push(p.codecs.slice(0, 2).join(" / "));
      const hdrHtml = p.hdr ? ` • <span class="hdr-pill">HDR</span>` : "";
      return `
        <div class="preset-card ${p.is_4k ? "is-4k" : ""}">
          <div class="preset-top">
            <span class="preset-label">${esc(p.label)}</span>
            <span class="preset-badge ${p.is_4k ? "uhd" : ""}">${esc(p.badge)}</span>
          </div>
          <div class="preset-specs-line">${esc(parts.join(" • "))}${hdrHtml}</div>
          <div class="preset-footer">
            <span class="preset-size">${esc(p.filesize_str)}</span>
            <button type="button" class="btn btn-primary btn-sm dl-preset-btn" data-height="${p.height}">
              Download
            </button>
          </div>
        </div>
      `;
    }).join("");

    grid.querySelectorAll(".dl-preset-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const useQueue = $("optThumbnail").checked || $("optSubs").checked;
        if (useQueue) {
          startDownloadJob("video", {
            url: state.media.webpage_url,
            title: state.media.title,
            height: Number(btn.dataset.height),
            container: $("videoContainer").value,
            codec_pref: $("videoCodec").value,
            embed_chapters: $("optChapters").checked,
            embed_thumbnail: $("optThumbnail").checked,
            embed_subs: $("optSubs").checked,
          });
          return;
        }
        const qs = new URLSearchParams({
          url: state.media.webpage_url,
          id: state.media.id || "",
          height: btn.dataset.height,
          container: $("videoContainer").value,
          codec_pref: $("videoCodec").value,
        });
        triggerInstantDownload(`/api/stream/video?${qs.toString()}`, btn);
      });
    });
  }

  function renderRawStreams(data) {
    $("rawVideoBody").innerHTML = (data.video_streams || []).map((v) => `
      <tr>
        <td><code>${esc(v.format_id)}</code></td>
        <td>${v.width}×${v.height}</td>
        <td>${v.fps}</td>
        <td>${esc(v.vcodec)} ${v.dynamic_range !== "SDR" ? esc(v.dynamic_range) : ""}</td>
        <td>${esc(v.ext)}</td>
        <td>${esc(v.filesize_str)}</td>
        <td><button type="button" class="btn btn-ghost btn-sm raw-dl-btn" data-fid="${esc(v.format_id)}" data-h="${v.height}">Get</button></td>
      </tr>
    `).join("");

    $("rawVideoBody").querySelectorAll(".raw-dl-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const qs = new URLSearchParams({
          url: state.media.webpage_url,
          id: state.media.id || "",
          height: btn.dataset.h,
          format_id: btn.dataset.fid,
          container: $("videoContainer").value,
        });
        triggerInstantDownload(`/api/stream/video?${qs.toString()}`, btn);
      });
    });

    $("rawAudioBody").innerHTML = (data.audio_streams || []).map((a) => `
      <tr>
        <td><code>${esc(a.format_id)}</code></td>
        <td>${esc(a.acodec)}</td>
        <td>${a.abr ? a.abr + " kbps" : "-"}</td>
        <td>${esc(a.ext)}</td>
        <td>${esc(a.filesize_str)}</td>
      </tr>
    `).join("");
  }

  // TAB 2: Audio Studio
  document.querySelectorAll(".audio-dl-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!state.media) return;
      const card = btn.closest(".audio-card");
      if ($("audioEmbedThumb").checked) {
        startDownloadJob("audio", {
          url: state.media.webpage_url,
          title: state.media.title,
          audio_format: card.dataset.format,
          bitrate: card.dataset.bitrate,
          embed_thumbnail: true,
        });
        return;
      }
      const qs = new URLSearchParams({
        url: state.media.webpage_url,
        id: state.media.id || "",
        audio_format: card.dataset.format,
        bitrate: card.dataset.bitrate,
      });
      triggerInstantDownload(`/api/stream/audio?${qs.toString()}`, btn);
    });
  });

  // TAB 3: Clipper & GIF
  document.querySelectorAll("[data-clip-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.clipMode = btn.dataset.clipMode;
      document.querySelectorAll("[data-clip-mode]").forEach((b) => {
        b.classList.toggle("active", b.dataset.clipMode === state.clipMode);
      });
      $("clipVideoOptions").classList.toggle("hidden", state.clipMode !== "clip");
      $("clipGifOptions").classList.toggle("hidden", state.clipMode !== "gif");
      $("startClipBtn").textContent = state.clipMode === "gif" ? "Create Animated GIF" : "Download Cut Segment";
    });
  });

  function updateClipReadout() {
    const s = parseSec($("clipStart").value);
    const e = parseSec($("clipEnd").value);
    const diff = Math.max(0, e - s);
    $("clipDurReadout").textContent = `${diff.toFixed(0)}s (${fmtSec(diff)})`;
  }

  function renderClipperDefaults(data) {
    const dur = Math.max(10, Math.round(data.duration || 60));
    const startSlider = $("clipStartSlider");
    const endSlider = $("clipEndSlider");
    startSlider.max = dur;
    endSlider.max = dur;
    const defEnd = Math.min(dur, 15);
    startSlider.value = 0;
    endSlider.value = defEnd;
    $("clipStart").value = "0:00";
    $("clipEnd").value = fmtSec(defEnd);
    updateClipReadout();

    // Chapters quick fill
    const chapters = data.chapters || [];
    const chBox = $("clipChaptersQuick");
    const chList = $("clipChaptersList");
    if (chapters.length) {
      chBox.classList.remove("hidden");
      chList.innerHTML = chapters.slice(0, 20).map((ch, idx) => `
        <button type="button" class="chapter-chip" data-idx="${idx}">
          ${esc(ch.start_str)} — ${esc(ch.title)}
        </button>
      `).join("");
      chList.querySelectorAll(".chapter-chip").forEach((btn) => {
        btn.addEventListener("click", () => {
          const ch = chapters[Number(btn.dataset.idx)];
          const s = Math.floor(ch.start_time || 0);
          const e = Math.floor(ch.end_time || Math.min(dur, s + 30));
          $("clipStart").value = fmtSec(s);
          $("clipEnd").value = fmtSec(e);
          startSlider.value = s;
          endSlider.value = e;
          updateClipReadout();
        });
      });
    } else {
      chBox.classList.add("hidden");
    }
  }

  $("clipStartSlider").addEventListener("input", () => {
    const s = Number($("clipStartSlider").value);
    const e = Number($("clipEndSlider").value);
    if (s >= e) {
      $("clipEndSlider").value = Math.min(Number($("clipEndSlider").max), s + 1);
      $("clipEnd").value = fmtSec($("clipEndSlider").value);
    }
    $("clipStart").value = fmtSec(s);
    updateClipReadout();
  });

  $("clipEndSlider").addEventListener("input", () => {
    const s = Number($("clipStartSlider").value);
    const e = Number($("clipEndSlider").value);
    if (e <= s) {
      $("clipStartSlider").value = Math.max(0, e - 1);
      $("clipStart").value = fmtSec($("clipStartSlider").value);
    }
    $("clipEnd").value = fmtSec(e);
    updateClipReadout();
  });

  $("clipStart").addEventListener("change", updateClipReadout);
  $("clipEnd").addEventListener("change", updateClipReadout);

  $("startClipBtn").addEventListener("click", () => {
    if (!state.media) return;
    if (state.clipMode === "gif") {
      startDownloadJob("gif", {
        url: state.media.webpage_url,
        title: state.media.title,
        start_time: $("clipStart").value,
        end_time: $("clipEnd").value,
        fps: Number($("gifFps").value),
        width: Number($("gifWidth").value),
      });
    } else {
      const qs = new URLSearchParams({
        url: state.media.webpage_url,
        id: state.media.id || "",
        start_time: $("clipStart").value,
        end_time: $("clipEnd").value,
        height: $("clipHeight").value,
        container: $("clipContainer").value,
      });
      triggerInstantDownload(`/api/stream/clip?${qs.toString()}`, $("startClipBtn"));
    }
  });

  // TAB 4: Subtitles
  function renderSubtitles(data) {
    const subs = data.subtitles || [];
    const select = $("subLangSelect");
    const empty = $("subEmptyState");
    const box = $("subPreviewBox");
    box.classList.add("hidden");
    $("copySubBtn").classList.add("hidden");

    if (!subs.length) {
      select.innerHTML = `<option value="">None available</option>`;
      empty.classList.remove("hidden");
      $("previewSubBtn").disabled = true;
      $("downloadSubBtn").disabled = true;
      return;
    }

    empty.classList.add("hidden");
    $("previewSubBtn").disabled = false;
    $("downloadSubBtn").disabled = false;
    select.innerHTML = subs.map((s) => `<option value="${esc(s.lang)}">${esc(s.name)} (${esc(s.lang)})</option>`).join("");
  }

  $("previewSubBtn").addEventListener("click", async () => {
    if (!state.media) return;
    const lang = $("subLangSelect").value;
    const format = $("subFormatSelect").value;
    if (!lang) return;
    $("previewSubBtn").disabled = true;
    $("previewSubBtn").textContent = "Loading...";
    try {
      const res = await fetch("/api/subtitles", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: state.media.webpage_url,
          lang,
          format,
          download: false,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load subtitles.");
      const box = $("subPreviewBox");
      box.textContent = data.content || "(Empty)";
      box.classList.remove("hidden");
      $("copySubBtn").classList.remove("hidden");
    } catch (err) {
      showError(err.message);
    } finally {
      $("previewSubBtn").disabled = false;
      $("previewSubBtn").textContent = "Preview";
    }
  });

  $("downloadSubBtn").addEventListener("click", async () => {
    if (!state.media) return;
    const lang = $("subLangSelect").value;
    const format = $("subFormatSelect").value;
    if (!lang) return;
    try {
      const res = await fetch("/api/subtitles", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: state.media.webpage_url,
          lang,
          format,
          download: false,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Subtitle download failed.");
      const blob = new Blob([data.content], { type: "text/plain;charset=utf-8" });
      const a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = data.filename || `subtitles.${lang}.${format}`;
      a.click();
      URL.revokeObjectURL(a.href);
    } catch (err) {
      showError(err.message);
    }
  });

  $("copySubBtn").addEventListener("click", async () => {
    await navigator.clipboard.writeText($("subPreviewBox").textContent);
    $("copySubBtn").textContent = "Copied!";
    setTimeout(() => { $("copySubBtn").textContent = "Copy Text"; }, 1500);
  });

  // TAB 5: Thumbnails & Metadata
  function renderThumbnailsAndMeta(data) {
    const grid = $("thumbnailsGrid");
    const thumbs = data.thumbnails || [];
    grid.innerHTML = thumbs.map((t) => {
      const base = `/api/thumbnail?url=${encodeURIComponent(t.url)}&title=${encodeURIComponent(data.title || "thumb")}`;
      return `
        <div class="thumb-card">
          <img src="${esc(t.url)}" alt="${esc(t.label)}" loading="lazy" />
          <div class="thumb-card-body">
            <div class="thumb-card-title">${esc(t.label)}</div>
            <div class="thumb-btns">
              <a class="btn btn-primary btn-sm" href="${base}&format=jpg">JPG</a>
              <a class="btn btn-outline btn-sm" href="${base}&format=png">PNG</a>
              <a class="btn btn-outline btn-sm" href="${base}&format=webp">WebP</a>
            </div>
          </div>
        </div>
      `;
    }).join("");

    const tags = data.tags || [];
    $("tagsContainer").innerHTML = tags.length
      ? tags.map((tag) => `<span class="tag-pill">${esc(tag)}</span>`).join("")
      : `<span class="meta-muted">No public tags on this video.</span>`;
    $("descBox").textContent = data.description || "No description.";
  }

  $("copyTagsBtn").addEventListener("click", async () => {
    if (!state.media?.tags?.length) return;
    await navigator.clipboard.writeText(state.media.tags.join(", "));
    $("copyTagsBtn").textContent = "Copied!";
    setTimeout(() => { $("copyTagsBtn").textContent = "Copy Tags"; }, 1500);
  });

  $("copyDescBtn").addEventListener("click", async () => {
    if (!state.media?.description) return;
    await navigator.clipboard.writeText(state.media.description);
    $("copyDescBtn").textContent = "Copied!";
    setTimeout(() => { $("copyDescBtn").textContent = "Copy"; }, 1500);
  });

  // TAB 6: Playlist Batch
  function renderPlaylist(data) {
    $("playlistTitle").textContent = data.title || "Playlist Batch Downloader";
    $("playlistSubtitle").textContent = `${data.entry_count} videos • By ${data.uploader}`;
    const list = $("playlistItems");
    const entries = data.entries || [];

    list.innerHTML = entries.map((item, i) => `
      <label class="pl-item">
        <input type="checkbox" class="pl-check" data-idx="${i}" checked />
        <img src="${esc(item.thumbnail)}" alt="" loading="lazy" />
        <div>
          <div class="pl-item-title">${item.index}. ${esc(item.title)}</div>
          <div class="pl-item-sub">${esc(item.uploader)} • ${esc(item.duration_str)}</div>
        </div>
        <span class="spec-tag">#${item.index}</span>
      </label>
    `).join("");

    const updateCount = () => {
      const cnt = list.querySelectorAll(".pl-check:checked").length;
      $("plSelectedCount").textContent = `${cnt} of ${entries.length} selected`;
    };
    list.querySelectorAll(".pl-check").forEach((cb) => cb.addEventListener("change", updateCount));
    updateCount();

    $("plSelectAll").onclick = () => {
      list.querySelectorAll(".pl-check").forEach((cb) => { cb.checked = true; });
      updateCount();
    };
    $("plSelectNone").onclick = () => {
      list.querySelectorAll(".pl-check").forEach((cb) => { cb.checked = false; });
      updateCount();
    };
  }

  $("plMode").addEventListener("change", () => {
    const isAudio = $("plMode").value === "audio";
    $("plHeightWrap").classList.toggle("hidden", isAudio);
    $("plAudioWrap").classList.toggle("hidden", !isAudio);
  });

  $("plDownloadBtn").addEventListener("click", () => {
    if (!state.media || state.media.type !== "playlist") return;
    const selected = [];
    document.querySelectorAll(".pl-check:checked").forEach((cb) => {
      const entry = state.media.entries[Number(cb.dataset.idx)];
      if (entry) selected.push(entry);
    });
    if (!selected.length) {
      showError("Please select at least one video from the playlist.");
      return;
    }
    startDownloadJob("playlist", {
      title: state.media.title,
      items: selected,
      mode: $("plMode").value,
      height: Number($("plHeight").value),
      audio_format: $("plAudioFormat").value,
    });
  });

  // Job Queue & Polling
  async function startDownloadJob(tool, payload) {
    hideError();
    try {
      const res = await fetch("/api/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          tool,
          ...payload,
        }),
      });
      const job = await res.json();
      if (!res.ok) throw new Error(job.error || "Failed to start download.");

      state.jobs.unshift(job);
      renderJobs();
      ensurePolling();
      $("queueSection").scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (err) {
      showError(err.message);
    }
  }

  function ensurePolling() {
    if (state.pollTimer) return;
    state.pollTimer = setInterval(pollJobs, 900);
  }

  async function pollJobs() {
    const active = state.jobs.filter((j) => j.status !== "completed" && j.status !== "error");
    if (!active.length) {
      clearInterval(state.pollTimer);
      state.pollTimer = null;
      return;
    }
    try {
      const res = await fetch("/api/jobs");
      if (!res.ok) return;
      const data = await res.json();
      state.jobs = data.jobs || [];

      // Trigger automatic browser download once per completed job
      for (const job of state.jobs) {
        if (job.status === "completed" && !state.autoSavedIds.has(job.job_id)) {
          state.autoSavedIds.add(job.job_id);
          const a = document.createElement("a");
          a.href = `/api/file/${job.job_id}`;
          a.download = job.filename || "download";
          document.body.appendChild(a);
          a.click();
          a.remove();
        }
      }
      renderJobs();
    } catch {
      // ignore transient poll hiccup
    }
  }

  function renderJobs() {
    const hasJobs = state.jobs.length > 0;
    $("queueBadge").textContent = state.jobs.length;
    $("scrollQueueBtn").classList.toggle("hidden", !hasJobs);
    $("queueSection").classList.toggle("hidden", !hasJobs);
    const list = $("queueList");
    if (!hasJobs) {
      list.innerHTML = "";
      return;
    }

    list.innerHTML = state.jobs.map((j) => {
      const isDone = j.status === "completed";
      const isErr = j.status === "error";
      const fillCls = isDone ? "done" : (isErr ? "err" : "");
      const metaParts = [j.tool.toUpperCase(), j.stage];
      if (j.speed) metaParts.push(j.speed);
      if (j.eta) metaParts.push(`ETA ${j.eta}`);
      if (j.filesize_str) metaParts.push(j.filesize_str);

      return `
        <div class="job-card">
          <div class="job-top">
            <div>
              <div class="job-title">${esc(j.title)}</div>
              <div class="job-meta">${esc(isErr ? (j.error || "Error") : metaParts.filter(Boolean).join(" • "))}</div>
            </div>
            <div>
              ${isDone ? `<a class="btn btn-primary btn-sm" href="/api/file/${j.job_id}">Save (${esc(j.filesize_str)})</a>` : ""}
            </div>
          </div>
          <div class="progress-track">
            <div class="progress-fill ${fillCls}" style="width: ${isErr ? 100 : (j.progress || 0)}%"></div>
          </div>
        </div>
      `;
    }).join("");
    }
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = $("toast");
    if (!el) return;
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.add("hidden"), 2600);
  }

  initMediaWorkspace();

  // Contact form submission
  $("contactForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const statusEl = $("contactStatus");
    const submitBtn = $("contactSubmitBtn");
    statusEl.textContent = "";
    statusEl.classList.remove("err");
    submitBtn.disabled = true;
    submitBtn.textContent = "Sending...";

    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: $("contactName").value.trim(),
          email: $("contactEmail").value.trim(),
          subject: $("contactSubject").value.trim(),
          message: $("contactMessage").value.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to send message.");
      statusEl.textContent = data.message || "Message sent!";
      $("contactForm").reset();
      showToast("Message sent successfully!");
    } catch (err) {
      statusEl.textContent = err.message;
      statusEl.classList.add("err");
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = "Send Message";
    }
  });

  // Theme toggle (White default, optional Night mode)
  function applyTheme(theme) {
    const isDark = theme === "dark";
    document.documentElement.setAttribute("data-theme", isDark ? "dark" : "light");
    const iconEl = $("themeIcon");
    if (iconEl && window.YT4K_UI_ICONS) {
      iconEl.innerHTML = isDark ? window.YT4K_UI_ICONS.sun : window.YT4K_UI_ICONS.moon;
    }
    if ($("themeLabel")) $("themeLabel").textContent = isDark ? "Light" : "Night";
  }

  const savedTheme = localStorage.getItem("yt4k_theme") || "light";
  applyTheme(savedTheme);

  $("themeToggleBtn").addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
    const next = current === "dark" ? "light" : "dark";
    localStorage.setItem("yt4k_theme", next);
    applyTheme(next);
  });

  // Clickable Info Section (FAQ, Disclaimer, Contact Us)
  let activeInfoKey = null;
  document.querySelectorAll(".info-pill[data-info]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.dataset.info;
      const nextKey = activeInfoKey === key ? null : key;
      activeInfoKey = nextKey;

      document.querySelectorAll(".info-pill[data-info]").forEach((b) => {
        b.classList.toggle("active", b.dataset.info === nextKey);
      });
      document.querySelectorAll(".info-drawer").forEach((panel) => {
        panel.classList.toggle("hidden", panel.id !== `info-${nextKey}`);
      });

      if (nextKey) {
        $(`info-${nextKey}`).scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    });
  });
})();
