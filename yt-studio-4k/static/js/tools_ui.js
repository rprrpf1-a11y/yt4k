(() => {
  const categories = window.YT4K_TOOLS || [];
  const $ = (id) => document.getElementById(id);

  let activeCategoryId = null;
  let showAllTools = false;
  let searchQuery = "";

  function esc(str) {
    const d = document.createElement("div");
    d.textContent = str ?? "";
    return d.innerHTML;
  }

  function renderCategories() {
    const grid = $("categoriesGrid");
    if (!grid) return;

    grid.innerHTML = categories.map((cat) => {
      const isActive = !showAllTools && activeCategoryId === cat.id;
      const catSvg = (window.YT4K_CAT_ICONS && window.YT4K_CAT_ICONS[cat.id]) || esc(cat.badge);
      return `
        <button type="button" class="category-card ${isActive ? "active" : ""}" data-cat="${esc(cat.id)}">
          <div class="cat-top">
            <span class="cat-badge" style="--cat-accent: ${esc(cat.accent)}">${catSvg}</span>
            <span class="cat-count">${esc(cat.countLabel)}</span>
          </div>
          <div class="cat-title">${esc(cat.title)}</div>
          <div class="cat-desc">${esc(cat.desc)}</div>
        </button>
      `;
    }).join("");

    grid.querySelectorAll(".category-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        showAllTools = false;
        $("toggleAllToolsBtn").textContent = "View All Tools (64)";
        const id = btn.dataset.cat;
        activeCategoryId = activeCategoryId === id ? null : id;
        renderCategories();
        renderToolsDrawer();
      });
    });
  }

  function renderToolsDrawer() {
    const drawer = $("categoryToolsDrawer");
    const listWrap = $("categoryToolsBody");
    if (!drawer || !listWrap) return;

    const q = searchQuery.trim().toLowerCase();
    if (!q && !showAllTools && !activeCategoryId) {
      drawer.classList.add("hidden");
      listWrap.innerHTML = "";
      return;
    }

    drawer.classList.remove("hidden");
    let selectedCats = (q || showAllTools)
      ? categories
      : categories.filter((c) => c.id === activeCategoryId);

    if (q) {
      selectedCats = selectedCats
        .map((cat) => ({
          ...cat,
          tools: cat.tools.filter((t) =>
            t.name.toLowerCase().includes(q) ||
            t.desc.toLowerCase().includes(q) ||
            cat.title.toLowerCase().includes(q)
          ),
        }))
        .filter((cat) => cat.tools.length > 0);
    }

    if (!selectedCats.length) {
      listWrap.innerHTML = `<div class="empty-note" style="margin:0;">No tools matched "${esc(searchQuery)}". Try another keyword.</div>`;
      return;
    }

    listWrap.innerHTML = selectedCats.map((cat) => `
      <div class="tool-group-block">
        <div class="tool-group-head" style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px;">
          <h4 style="margin:0;">${esc(cat.title)} <span class="meta-muted">(${q ? cat.tools.length + " matched" : esc(cat.countLabel)})</span></h4>
          ${cat.externalUrl ? `<a href="${esc(cat.externalUrl)}" target="_blank" rel="noopener" class="btn btn-primary btn-sm">Open PDF Suite ↗</a>` : ""}
        </div>
        <div class="tools-mini-grid">
          ${cat.tools.map((t) => {
            const typeLabel = t.kind === "url"
              ? "Open Tool ↗"
              : (t.kind === "external" ? "PDF Tool ↗" : (t.kind === "convert" ? "Converter" : (t.kind === "image" ? "Image" : "Toolkit")));
            const toolSvg = window.YT4K_GET_TOOL_ICON ? window.YT4K_GET_TOOL_ICON(t) : "";
            return `
              <div class="tool-mini-card" data-cat="${esc(cat.id)}" data-tool="${esc(t.id)}" role="button" tabindex="0">
                <div class="tool-mini-top">
                  <div class="tool-title-group">
                    <span class="tool-icon-box" style="--tool-accent: ${esc(cat.accent)}">${toolSvg}</span>
                    <span class="tool-mini-name">${esc(t.name)}</span>
                  </div>
                  <span class="tool-kind-pill kind-${esc(t.kind)}">${typeLabel}</span>
                </div>
                <div class="tool-mini-desc">${esc(t.desc)}</div>
                <div class="tool-mini-foot">
                  ${t.kind === "external"
                    ? `<a href="${esc(t.href)}" target="_blank" rel="noopener" class="tool-guide-link" onclick="event.stopPropagation()">Open Tool ↗</a>`
                    : `<a href="/tools/${esc(t.slug)}" class="tool-guide-link" onclick="event.stopPropagation()">Guide ↗</a>`}
                </div>
              </div>
            `;
          }).join("")}
        </div>
      </div>
    `).join("");

    listWrap.querySelectorAll(".tool-mini-card").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cat = categories.find((c) => c.id === btn.dataset.cat);
        const tool = cat?.tools.find((t) => t.id === btn.dataset.tool);
        if (tool) handleToolClick(tool);
      });
    });

    if (!showAllTools && !q) {
      drawer.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }

  $("toggleAllToolsBtn")?.addEventListener("click", () => {
    searchQuery = "";
    if ($("toolSearchInput")) $("toolSearchInput").value = "";
    if ($("toolSearchClearBtn")) $("toolSearchClearBtn").classList.add("hidden");
    showAllTools = !showAllTools;
    if (showAllTools) activeCategoryId = null;
    $("toggleAllToolsBtn").textContent = showAllTools ? "Collapse Tools" : "View All Tools (64)";
    renderCategories();
    renderToolsDrawer();
  });

  $("toolSearchInput")?.addEventListener("input", (e) => {
    searchQuery = e.target.value || "";
    $("toolSearchClearBtn")?.classList.toggle("hidden", !searchQuery.trim());
    renderToolsDrawer();
  });

  $("toolSearchClearBtn")?.addEventListener("click", () => {
    searchQuery = "";
    $("toolSearchInput").value = "";
    $("toolSearchClearBtn").classList.add("hidden");
    renderToolsDrawer();
    $("toolSearchInput").focus();
  });

  $("quickConverterBtn")?.addEventListener("click", () => {
    window.YT4K_OPEN_TOOL?.("mp4-to-mp3-converter");
  });

  function handleToolClick(tool) {
    if (tool.kind === "external" && tool.href) {
      window.open(tool.href, "_blank", "noopener");
      return;
    }

    if (tool.kind === "url") {
      const input = $("urlInput");
      if (!input) {
        window.location.href = `/tools/${tool.slug}`;
        return;
      }
      const workspaceVisible = !$("mediaWorkspace")?.classList.contains("hidden");
      if (workspaceVisible && tool.tab) {
        const tabBtn = document.querySelector(`.tab-btn[data-tab="${tool.tab}"]`);
        if (tabBtn && !tabBtn.classList.contains("hidden")) {
          tabBtn.click();
          $("mediaWorkspace").scrollIntoView({ behavior: "smooth", block: "start" });
          return;
        }
      }
      if (tool.placeholder) input.placeholder = tool.placeholder;
      input.focus();
      input.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }

    currentToolForModal = tool;
    if (tool.kind === "convert") {
      openConverterModal(tool);
      return;
    }

    if (tool.kind === "image") {
      openImageModal(tool);
      return;
    }

    if (tool.kind === "growth") {
      openGrowthModal(tool);
    }
  }

  function catAccent(tool) {
    for (const c of categories) {
      if (c.tools.some((t) => t.id === tool.id)) return c.accent;
    }
    return "#ff2e4c";
  }

  function openImageModal(tool) {
    const act = tool.action || "convert";
    const extraFields = {
      compress: `
        <label class="field-box">
          <span>Quality</span>
          <select id="imgQuality" class="modal-select">
            <option value="80">80% (Balanced)</option>
            <option value="60" selected>60% (Small)</option>
            <option value="40">40% (Smallest)</option>
          </select>
        </label>`,
      resize: `
        <label class="field-box">
          <span>Target Width (px)</span>
          <input id="imgWidth" type="number" value="1280" min="32" max="8000" />
        </label>`,
      crop: `
        <label class="field-box">
          <span>Aspect Ratio</span>
          <select id="imgRatio" class="modal-select">
            <option value="16:9" selected>16:9 (YouTube Thumbnail)</option>
            <option value="9:16">9:16 (Reels / Shorts)</option>
            <option value="1:1">1:1 (Square)</option>
            <option value="4:5">4:5 (IG Portrait)</option>
          </select>
        </label>`,
      transform: `
        <label class="field-box">
          <span>Transform</span>
          <select id="imgTransform" class="modal-select">
            <option value="rotate90">Rotate 90° CW</option>
            <option value="rotate180">Rotate 180°</option>
            <option value="rotate270">Rotate 90° CCW</option>
            <option value="fliph">Flip Horizontal</option>
            <option value="flipv">Flip Vertical</option>
          </select>
        </label>`,
      filter: `
        <label class="field-box">
          <span>Filter Effect</span>
          <select id="imgEffect" class="modal-select">
            <option value="grayscale">Grayscale</option>
            <option value="blur">Soft Blur</option>
            <option value="sharpen">Sharpen</option>
          </select>
        </label>`,
    };
    const extraHtml = extraFields[act] || "<div></div>";

    openModal(tool.name, tool.desc, `
      <form id="localImageForm" class="modal-form">
        <label class="field-box">
          <span>Select Image File (JPG, PNG, WebP, BMP)</span>
          <input id="imgFileInput" type="file" accept="image/*" required />
        </label>
        <div class="contact-row">
          <label class="field-box">
            <span>Output Format</span>
            <select id="imgFormat" class="modal-select">
              <option value="webp" ${tool.format === "webp" ? "selected" : ""}>WebP</option>
              <option value="jpg" ${tool.format === "jpg" ? "selected" : ""}>JPG</option>
              <option value="png" ${tool.format === "png" ? "selected" : ""}>PNG</option>
              <option value="bmp">BMP</option>
              <option value="ico">ICO (Favicon)</option>
            </select>
          </label>
          ${extraHtml}
        </div>
        <div class="contact-footer">
          <span id="imgStatus" class="contact-status"></span>
          <button id="imgSubmitBtn" type="submit" class="btn btn-primary btn-sm">Process &amp; Download</button>
        </div>
      </form>
    `);

    $("localImageForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const file = $("imgFileInput").files?.[0];
      if (!file) return;
      const btn = $("imgSubmitBtn");
      const status = $("imgStatus");
      status.textContent = "Processing image...";
      status.classList.remove("err");
      btn.disabled = true;

      const fd = new FormData();
      fd.append("file", file);
      fd.append("action", act);
      fd.append("format", $("imgFormat").value);
      if ($("imgQuality")) fd.append("quality", $("imgQuality").value);
      if ($("imgWidth")) fd.append("width", $("imgWidth").value);
      if ($("imgRatio")) fd.append("ratio", $("imgRatio").value);
      if ($("imgTransform")) fd.append("transform", $("imgTransform").value);
      if ($("imgEffect")) fd.append("effect", $("imgEffect").value);

      try {
        const res = await fetch("/api/image", { method: "POST", body: fd });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.error || "Image processing failed.");
        }
        const blob = await res.blob();
        const disp = res.headers.get("Content-Disposition") || "";
        const match = disp.match(/filename\*=UTF-8''([^;]+)|filename="([^"]+)"/i);
        const fname = match ? decodeURIComponent(match[1] || match[2]) : `processed.${$("imgFormat").value}`;
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = fname;
        a.click();
        URL.revokeObjectURL(a.href);
        status.textContent = "Processed & downloaded!";
      } catch (err) {
        status.textContent = err.message;
        status.classList.add("err");
      } finally {
        btn.disabled = false;
      }
    });
  }

  // Modal Helpers
  let currentToolForModal = null;
  const modal = $("toolModal");
  const modalTitle = $("toolModalTitle");
  const modalDesc = $("toolModalDesc");
  const modalBody = $("toolModalBody");

  function openModal(title, desc, html) {
    modalTitle.textContent = title;
    modalDesc.textContent = desc;
    const iconEl = $("toolModalIcon");
    if (iconEl) {
      const t = currentToolForModal;
      iconEl.style.setProperty("--tool-accent", t ? catAccent(t) : "#ff2e4c");
      iconEl.innerHTML = (t && window.YT4K_GET_TOOL_ICON) ? window.YT4K_GET_TOOL_ICON(t) : "";
      iconEl.classList.toggle("hidden", !t);
    }
    modalBody.innerHTML = html;
    modal.classList.remove("hidden");
  }

  function closeModal() {
    modal.classList.add("hidden");
    modalBody.innerHTML = "";
  }

  $("toolModalClose")?.addEventListener("click", closeModal);
  modal?.addEventListener("click", (e) => {
    if (e.target === modal) closeModal();
  });

  function openConverterModal(tool) {
    const isTrim = tool.action === "trim";
    const isGif = tool.action === "gif";
    const isCompress = tool.action === "compress";
    const isConvert = tool.action === "convert";

    openModal(tool.name, tool.desc, `
      <form id="localConvertForm" class="modal-form">
        <label class="field-box">
          <span>Select Local Video or Audio File</span>
          <input id="convFileInput" type="file" accept="video/*,audio/*" required />
        </label>
        ${isConvert ? `
          <div class="contact-row">
            <label class="field-box">
              <span>Output Format</span>
              <select id="convFormat" class="modal-select">
                <option value="mp3" ${tool.format === "mp3" ? "selected" : ""}>MP3 (Audio)</option>
                <option value="m4a" ${tool.format === "m4a" ? "selected" : ""}>M4A / AAC (Audio)</option>
                <option value="wav" ${tool.format === "wav" ? "selected" : ""}>WAV (Lossless)</option>
                <option value="flac" ${tool.format === "flac" ? "selected" : ""}>FLAC (Lossless)</option>
                <option value="opus" ${tool.format === "opus" ? "selected" : ""}>OPUS (Audio)</option>
                <option value="mp4" ${tool.format === "mp4" ? "selected" : ""}>MP4 (Video H.264)</option>
              </select>
            </label>
            <label class="field-box">
              <span>Bitrate</span>
              <select id="convBitrate" class="modal-select">
                <option value="320" selected>320 kbps</option>
                <option value="192">192 kbps</option>
                <option value="128">128 kbps</option>
              </select>
            </label>
          </div>
        ` : ""}
        ${(isTrim || isGif) ? `
          <div class="contact-row">
            <label class="field-box">
              <span>Start Time (MM:SS)</span>
              <input id="convStart" type="text" value="0:00" placeholder="0:00" />
            </label>
            <label class="field-box">
              <span>End Time (MM:SS)</span>
              <input id="convEnd" type="text" value="0:10" placeholder="0:10" />
            </label>
          </div>
        ` : ""}
        ${isCompress ? `
          <label class="field-box">
            <span>Target Resolution</span>
            <select id="convHeight" class="modal-select">
              <option value="1080">1080p Full HD</option>
              <option value="720" selected>720p HD</option>
              <option value="480">480p Compact</option>
            </select>
          </label>
        ` : ""}
        <div class="contact-footer">
          <span id="convStatus" class="contact-status"></span>
          <button id="convSubmitBtn" type="submit" class="btn btn-primary btn-sm">Convert &amp; Download</button>
        </div>
      </form>
    `);

    $("localConvertForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const file = $("convFileInput").files?.[0];
      if (!file) return;
      const btn = $("convSubmitBtn");
      const status = $("convStatus");
      status.textContent = "Converting with FFmpeg...";
      status.classList.remove("err");
      btn.disabled = true;

      const fd = new FormData();
      fd.append("file", file);
      fd.append("action", tool.action || "convert");
      if ($("convFormat")) fd.append("format", $("convFormat").value);
      else fd.append("format", tool.format || "mp3");
      if ($("convBitrate")) fd.append("bitrate", $("convBitrate").value);
      if ($("convHeight")) fd.append("height", $("convHeight").value);
      if ($("convStart")) fd.append("start_time", $("convStart").value);
      if ($("convEnd")) fd.append("end_time", $("convEnd").value);

      try {
        const res = await fetch("/api/convert", { method: "POST", body: fd });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(err.error || "Conversion failed.");
        }
        const blob = await res.blob();
        const disp = res.headers.get("Content-Disposition") || "";
        const match = disp.match(/filename\*=UTF-8''([^;]+)|filename="([^"]+)"/i);
        const fname = match ? decodeURIComponent(match[1] || match[2]) : `converted.${tool.format || "mp3"}`;
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = fname;
        a.click();
        URL.revokeObjectURL(a.href);
        status.textContent = "Converted & downloaded!";
      } catch (err) {
        status.textContent = err.message;
        status.classList.add("err");
      } finally {
        btn.disabled = false;
      }
    });
  }

  function toUnicodeBold(text) {
    return text.replace(/[A-Za-z0-9]/g, (ch) => {
      const c = ch.charCodeAt(0);
      if (c >= 65 && c <= 90) return String.fromCodePoint(0x1D5D4 + (c - 65));
      if (c >= 97 && c <= 122) return String.fromCodePoint(0x1D5EE + (c - 97));
      if (c >= 48 && c <= 57) return String.fromCodePoint(0x1D7EC + (c - 48));
      return ch;
    });
  }

  function openGrowthModal(tool) {
    const w = tool.widget;

    if (w === "titleScorer") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <label class="field-box">
            <span>Enter Video Title</span>
            <input id="gwTitleInput" type="text" placeholder="e.g. How I Built a 4K Studio in 10 Minutes (Full Guide)" />
          </label>
          <div id="gwTitleStats" class="gw-output">Type a title to see length &amp; hook feedback.</div>
        </div>
      `);
      $("gwTitleInput").addEventListener("input", (e) => {
        const val = e.target.value.trim();
        const len = val.length;
        const status = len === 0 ? "Waiting..." : (len <= 60 ? "Optimal (won't truncate in Search)" : (len <= 70 ? "Good (borderline mobile truncation)" : "Too long — trim under 65 chars"));
        const hasNum = /\d/.test(val);
        const hasHook = /(how|why|best|secret|guide|tutorial|vs|top|review|202\d)/i.test(val);
        $("gwTitleStats").innerHTML = `
          <div><strong>Length:</strong> ${len} / 100 chars — ${status}</div>
          <div><strong>Number/Metric:</strong> ${hasNum ? "Yes (boosts CTR)" : "Add a number if relevant"}</div>
          <div><strong>Power Hook:</strong> ${hasHook ? "Detected" : "Consider adding a clear hook word"}</div>
        `;
      });
      return;
    }

    if (w === "tagFormatter") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <label class="field-box">
            <span>Paste Comma-Separated or Line-Separated Tags</span>
            <textarea id="gwTagIn" rows="4" placeholder="4k video, youtube downloader, mp3, 4k video"></textarea>
          </label>
          <div id="gwTagMeta" class="meta-muted">0 tags • 0 / 500 characters</div>
          <textarea id="gwTagOut" rows="3" readonly placeholder="Deduplicated clean tags..."></textarea>
          <button id="gwCopyBtn" type="button" class="btn btn-primary btn-sm">Copy Clean Tags</button>
        </div>
      `);
      $("gwTagIn").addEventListener("input", (e) => {
        const items = [...new Set(e.target.value.split(/[\n,]+/).map((s) => s.trim()).filter(Boolean))];
        const joined = items.join(", ");
        $("gwTagOut").value = joined;
        $("gwTagMeta").textContent = `${items.length} unique tags • ${joined.length} / 500 characters`;
      });
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwTagOut").value));
      return;
    }

    if (w === "chapterBuilder") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <label class="field-box">
            <span>Enter Chapters (one per line: "0:00 Intro")</span>
            <textarea id="gwChapIn" rows="5">0:00 Intro\n1:15 Setup\n3:40 4K Export</textarea>
          </label>
          <textarea id="gwChapOut" rows="5" readonly></textarea>
          <button id="gwCopyBtn" type="button" class="btn btn-primary btn-sm">Copy Chapters</button>
        </div>
      `);
      const sync = () => {
        const lines = $("gwChapIn").value.split("\n").map((l) => l.trim()).filter(Boolean);
        $("gwChapOut").value = "Chapters:\n" + lines.join("\n");
      };
      $("gwChapIn").addEventListener("input", sync);
      sync();
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwChapOut").value));
      return;
    }

    if (w === "embedGen") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <div class="contact-row">
            <label class="field-box">
              <span>YouTube URL or Video ID</span>
              <input id="gwEmbUrl" type="text" value="https://www.youtube.com/watch?v=aqz-KE-bpKQ" />
            </label>
            <label class="field-box">
              <span>Start At (seconds)</span>
              <input id="gwEmbStart" type="number" value="0" min="0" />
            </label>
          </div>
          <textarea id="gwEmbOut" rows="4" readonly></textarea>
          <button id="gwCopyBtn" type="button" class="btn btn-primary btn-sm">Copy HTML Embed</button>
        </div>
      `);
      const sync = () => {
        const raw = $("gwEmbUrl").value.trim();
        const m = raw.match(/(?:v=|youtu\.be\/|shorts\/)([A-Za-z0-9_-]{6,})/);
        const vid = m ? m[1] : raw;
        const start = Number($("gwEmbStart").value || 0);
        const q = start > 0 ? `?start=${start}` : "";
        $("gwEmbOut").value = `<div style="position:relative;padding-bottom:56.25%;height:0;overflow:hidden;"><iframe src="https://www.youtube.com/embed/${vid}${q}" style="position:absolute;top:0;left:0;width:100%;height:100%;border:0;" allowfullscreen></iframe></div>`;
      };
      $("gwEmbUrl").addEventListener("input", sync);
      $("gwEmbStart").addEventListener("input", sync);
      sync();
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwEmbOut").value));
      return;
    }

    if (w === "rpmCalc") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <div class="contact-row">
            <label class="field-box">
              <span>Monthly Views</span>
              <input id="gwViews" type="number" value="100000" min="0" />
            </label>
            <label class="field-box">
              <span>Estimated RPM ($)</span>
              <input id="gwRpm" type="number" value="3.5" step="0.1" min="0" />
            </label>
          </div>
          <div id="gwRevOut" class="gw-output"></div>
        </div>
      `);
      const sync = () => {
        const views = Number($("gwViews").value || 0);
        const rpm = Number($("gwRpm").value || 0);
        const monthly = (views / 1000) * rpm;
        $("gwRevOut").innerHTML = `
          <div><strong>Estimated Monthly Revenue:</strong> $${monthly.toFixed(2)}</div>
          <div><strong>Estimated Yearly Revenue:</strong> $${(monthly * 12).toFixed(2)}</div>
        `;
      };
      $("gwViews").addEventListener("input", sync);
      $("gwRpm").addEventListener("input", sync);
      sync();
      return;
    }

    if (w === "engageCalc") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <div class="contact-row">
            <label class="field-box"><span>Likes</span><input id="gwLikes" type="number" value="1200" /></label>
            <label class="field-box"><span>Comments</span><input id="gwComments" type="number" value="85" /></label>
          </div>
          <label class="field-box"><span>Followers</span><input id="gwFollowers" type="number" value="25000" /></label>
          <div id="gwEngOut" class="gw-output"></div>
        </div>
      `);
      const sync = () => {
        const l = Number($("gwLikes").value || 0);
        const c = Number($("gwComments").value || 0);
        const f = Math.max(1, Number($("gwFollowers").value || 1));
        const pct = ((l + c) / f) * 100;
        const rating = pct >= 6 ? "Very High" : (pct >= 3 ? "Strong" : (pct >= 1 ? "Average" : "Low"));
        $("gwEngOut").innerHTML = `<strong>Engagement Rate:</strong> ${pct.toFixed(2)}% (${rating})`;
      };
      ["gwLikes", "gwComments", "gwFollowers"].forEach((id) => $(id).addEventListener("input", sync));
      sync();
      return;
    }

    if (w === "igRatio") {
      openModal(tool.name, tool.desc, `
        <div class="gw-output">
          <div><strong>Reels &amp; Stories:</strong> 1080 × 1920 px (9:16)</div>
          <div><strong>Portrait Feed Post:</strong> 1080 × 1350 px (4:5)</div>
          <div><strong>Square Feed Post:</strong> 1080 × 1080 px (1:1)</div>
          <div><strong>Landscape Post:</strong> 1080 × 566 px (1.91:1)</div>
        </div>
      `);
      return;
    }

    if (w === "liStyler") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <label class="field-box">
            <span>Write Hook / Text to Convert to Bold Unicode</span>
            <input id="gwLiIn" type="text" placeholder="5 Lessons from Shipping 4K Video Tools:" />
          </label>
          <textarea id="gwLiOut" rows="3" readonly></textarea>
          <button id="gwCopyBtn" type="button" class="btn btn-primary btn-sm">Copy Styled Text</button>
        </div>
      `);
      $("gwLiIn").addEventListener("input", (e) => {
        $("gwLiOut").value = toUnicodeBold(e.target.value);
      });
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwLiOut").value));
      return;
    }

    if (w === "xThread") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <label class="field-box">
            <span>Paste Long Text to Split into 280-Char Thread Posts</span>
            <textarea id="gwXIn" rows="5" placeholder="Paste your long article or notes here..."></textarea>
          </label>
          <div id="gwXOut" class="gw-output"></div>
        </div>
      `);
      $("gwXIn").addEventListener("input", (e) => {
        const words = e.target.value.trim().split(/\s+/).filter(Boolean);
        const chunks = [];
        let cur = "";
        for (const word of words) {
          if ((cur + " " + word).trim().length > 265) {
            chunks.push(cur.trim());
            cur = word;
          } else {
            cur = (cur + " " + word).trim();
          }
        }
        if (cur) chunks.push(cur);
        $("gwXOut").innerHTML = chunks.length
          ? chunks.map((c, i) => `<div style="margin-bottom:8px;"><strong>${i + 1}/${chunks.length}:</strong> ${esc(c)}</div>`).join("")
          : "Type text above to split into thread posts.";
      });
      return;
    }

    if (w === "wordCounter") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <label class="field-box">
            <span>Paste or Type Text</span>
            <textarea id="gwWcIn" rows="5" placeholder="Start typing or paste text..."></textarea>
          </label>
          <div id="gwWcOut" class="gw-output">0 words • 0 characters • 0 sentences • ~0s read</div>
        </div>
      `);
      $("gwWcIn").addEventListener("input", (e) => {
        const txt = e.target.value;
        const words = txt.trim() ? txt.trim().split(/\s+/).length : 0;
        const chars = txt.length;
        const noSpace = txt.replace(/\s/g, "").length;
        const sentences = txt.trim() ? txt.split(/[.!?]+/).filter((s) => s.trim()).length : 0;
        const readSec = Math.ceil((words / 200) * 60);
        $("gwWcOut").innerHTML = `<strong>${words}</strong> words • <strong>${chars}</strong> chars (${noSpace} no spaces) • <strong>${sentences}</strong> sentences • ~${readSec}s read`;
      });
      return;
    }

    if (w === "caseConv") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <textarea id="gwCaseIn" rows="4" placeholder="Enter text to convert case..."></textarea>
          <div class="options-row">
            <button type="button" class="btn btn-outline btn-sm" data-case="upper">UPPERCASE</button>
            <button type="button" class="btn btn-outline btn-sm" data-case="lower">lowercase</button>
            <button type="button" class="btn btn-outline btn-sm" data-case="title">Title Case</button>
            <button type="button" class="btn btn-primary btn-sm" id="gwCopyBtn">Copy</button>
          </div>
        </div>
      `);
      modalBody.querySelectorAll("[data-case]").forEach((b) => {
        b.addEventListener("click", () => {
          const val = $("gwCaseIn").value;
          if (b.dataset.case === "upper") $("gwCaseIn").value = val.toUpperCase();
          else if (b.dataset.case === "lower") $("gwCaseIn").value = val.toLowerCase();
          else $("gwCaseIn").value = val.toLowerCase().replace(/\b\w/g, (c) => c.toUpperCase());
        });
      });
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwCaseIn").value));
      return;
    }

    if (w === "dedupLines") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <textarea id="gwDedupIn" rows="5" placeholder="Paste lines (duplicates & blank lines removed)..."></textarea>
          <textarea id="gwDedupOut" rows="5" readonly placeholder="Clean unique lines..."></textarea>
          <button type="button" class="btn btn-primary btn-sm" id="gwCopyBtn">Copy Clean Lines</button>
        </div>
      `);
      $("gwDedupIn").addEventListener("input", (e) => {
        const lines = [...new Set(e.target.value.split("\n").map((l) => l.trim()).filter(Boolean))];
        $("gwDedupOut").value = lines.join("\n");
      });
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwDedupOut").value));
      return;
    }

    if (w === "slugGen") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <label class="field-box">
            <span>Article / Video Title</span>
            <input id="gwSlugIn" type="text" placeholder="How to Convert MP4 to MP3 in 2026!" />
          </label>
          <input id="gwSlugOut" type="text" readonly placeholder="how-to-convert-mp4-to-mp3-in-2026" />
          <button type="button" class="btn btn-primary btn-sm" id="gwCopyBtn">Copy Slug</button>
        </div>
      `);
      $("gwSlugIn").addEventListener("input", (e) => {
        $("gwSlugOut").value = e.target.value.toLowerCase().trim()
          .replace(/[^a-z0-9\s-]/g, "")
          .replace(/\s+/g, "-")
          .replace(/-+/g, "-");
      });
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwSlugOut").value));
      return;
    }

    if (w === "findReplace") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <div class="contact-row">
            <label class="field-box"><span>Find</span><input id="gwFind" type="text" placeholder="old word" /></label>
            <label class="field-box"><span>Replace With</span><input id="gwRepl" type="text" placeholder="new word" /></label>
          </div>
          <textarea id="gwFrIn" rows="4" placeholder="Paste text here..."></textarea>
          <div class="options-row">
            <button type="button" class="btn btn-primary btn-sm" id="gwFrBtn">Replace All</button>
            <button type="button" class="btn btn-outline btn-sm" id="gwCopyBtn">Copy</button>
          </div>
        </div>
      `);
      $("gwFrBtn").addEventListener("click", () => {
        const find = $("gwFind").value;
        if (!find) return;
        $("gwFrIn").value = $("gwFrIn").value.split(find).join($("gwRepl").value);
      });
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwFrIn").value));
      return;
    }

    if (w === "sortLines") {
      openModal(tool.name, tool.desc, `
        <div class="modal-form">
          <textarea id="gwSortIn" rows="5" placeholder="Paste lines to sort..."></textarea>
          <div class="options-row">
            <button type="button" class="btn btn-outline btn-sm" id="gwSortAsc">Sort A → Z</button>
            <button type="button" class="btn btn-outline btn-sm" id="gwSortDesc">Sort Z → A</button>
            <button type="button" class="btn btn-primary btn-sm" id="gwCopyBtn">Copy</button>
          </div>
        </div>
      `);
      const sort = (desc) => {
        const lines = $("gwSortIn").value.split("\n").map((l) => l.trim()).filter(Boolean);
        lines.sort((a, b) => desc ? b.localeCompare(a) : a.localeCompare(b));
        $("gwSortIn").value = lines.join("\n");
      };
      $("gwSortAsc").addEventListener("click", () => sort(false));
      $("gwSortDesc").addEventListener("click", () => sort(true));
      $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwSortIn").value));
      return;
    }

    // Fallback clean text formatter for descBuilder / thumbPreview / igBio / igCaption
    openModal(tool.name, tool.desc, `
      <div class="modal-form">
        <label class="field-box">
          <span>Input Text / Template</span>
          <textarea id="gwGenIn" rows="4" placeholder="Enter your text, bio, or overlay title..."></textarea>
        </label>
        <textarea id="gwGenOut" rows="4" readonly placeholder="Formatted output..."></textarea>
        <button id="gwCopyBtn" type="button" class="btn btn-primary btn-sm">Copy Output</button>
      </div>
    `);
    $("gwGenIn").addEventListener("input", (e) => {
      const lines = e.target.value.split("\n").map((l) => l.trimEnd());
      $("gwGenOut").value = w === "igBio"
        ? lines.map((l) => l === "" ? "⠀" : l).join("\n")
        : lines.join("\n");
    });
    $("gwCopyBtn").addEventListener("click", () => navigator.clipboard.writeText($("gwGenOut").value));
  }

  window.YT4K_OPEN_TOOL = (slug) => {
    for (const cat of categories) {
      const found = cat.tools.find((t) => t.slug === slug);
      if (found) {
        handleToolClick(found);
        return;
      }
    }
  };

  // Pre-fill URL bar hint if arriving from a dedicated /tools/<slug> page
  const params = new URLSearchParams(window.location.search);
  const preToolSlug = params.get("tool");
  if (preToolSlug && $("urlInput")) {
    for (const cat of categories) {
      const found = cat.tools.find((t) => t.slug === preToolSlug);
      if (found && found.placeholder) {
        $("urlInput").placeholder = found.placeholder;
        $("urlInput").focus();
        break;
      }
    }
  }

  renderCategories();
})();
