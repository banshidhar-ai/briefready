(() => {
  const EXAMPLES = {
    website: "Build a modern website quickly.",
    mobile_app: "Build a clean iOS and Android mobile app with login and push notifications ASAP.",
    graphic_ui: "Design a modern logo and sleek Figma UI kit for our SaaS soon.",
  };

  const TEMPLATE_LABELS = {
    website: "Website",
    mobile_app: "Mobile App",
    graphic_ui: "Graphic / UI Design",
  };

  const requestTextarea = document.getElementById("request-textarea");
  const loadExampleBtn = document.getElementById("load-example-btn");
  const unlockBtn = document.getElementById("unlock-btn");
  const analyzeBtn = document.getElementById("analyze-btn");
  const errorBanner = document.getElementById("error-banner");

  const inputStage = document.getElementById("input-stage");
  const lockedStage = document.getElementById("locked-stage");
  const verbatimDisplay = document.getElementById("verbatim-display");

  const engineBadge = document.getElementById("engine-badge");
  const summaryPills = document.getElementById("summary-pills");
  const pillConfirmed = document.getElementById("pill-confirmed");
  const pillUnclear = document.getElementById("pill-unclear");
  const pillMissing = document.getElementById("pill-missing");

  const emptyOutput = document.getElementById("empty-output");
  const outputContent = document.getElementById("output-content");
  const printMetaLine = document.getElementById("print-meta-line");
  const printBriefMirror = document.getElementById("print-brief-mirror");

  const confirmedList = document.getElementById("confirmed-list");
  const unclearList = document.getElementById("unclear-list");
  const missingList = document.getElementById("missing-list");

  const draftBriefTextarea = document.getElementById("draft-brief-textarea");
  const deliverablesList = document.getElementById("deliverables-list");
  const addDeliverableBtn = document.getElementById("add-deliverable-btn");

  const questionsList = document.getElementById("questions-list");
  const addQuestionBtn = document.getElementById("add-question-btn");
  const questionsFormatLabel = document.getElementById("questions-format-label");

  const copyBriefBtn = document.getElementById("copy-brief-btn");
  const copyQuestionsBtn = document.getElementById("copy-questions-btn");
  const printPdfBtn = document.getElementById("print-pdf-btn");

  const projectTypeBtns = document.querySelectorAll("[data-project-type]");
  const aiModeBtns = document.querySelectorAll("[data-ai-mode]");
  const exportFormatBtns = document.querySelectorAll("[data-export-format]");

  let selectedProjectType = "website";
  let useAiMode = false;
  let exportFormat = "whatsapp";
  let isAnalyzing = false;
  let baseBriefCore = "";
  let deliverablesState = [];
  let questionsState = [];

  function showError(message) {
    errorBanner.textContent = message;
    errorBanner.classList.remove("hidden");
  }

  function clearError() {
    errorBanner.textContent = "";
    errorBanner.classList.add("hidden");
  }

  function setLockedMode(isLocked) {
    if (isLocked) {
      inputStage.classList.add("hidden");
      lockedStage.classList.remove("hidden");
      unlockBtn.classList.remove("hidden");
    } else {
      inputStage.classList.remove("hidden");
      lockedStage.classList.add("hidden");
      unlockBtn.classList.add("hidden");
    }
  }

  function updateSegmentedGroup(buttons, activeAttr, activeValue) {
    buttons.forEach((btn) => {
      const isMatch = btn.getAttribute(activeAttr) === String(activeValue);
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-checked", isMatch ? "true" : "false");
    });
  }

  function renderVerbatimText(originalText, highlightSpans) {
    verbatimDisplay.innerHTML = "";
    // Use Array.from so Unicode code point offsets from Python align 1-to-1 (emoji-safe)
    const chars = Array.from(originalText);
    const spans = Array.isArray(highlightSpans) ? highlightSpans : [];
    let cursor = 0;

    for (const span of spans) {
      const start = Number(span.start);
      const end = Number(span.end);
      if (Number.isNaN(start) || Number.isNaN(end) || start < cursor || end > chars.length) {
        continue;
      }
      if (start > cursor) {
        verbatimDisplay.appendChild(
          document.createTextNode(chars.slice(cursor, start).join(""))
        );
      }
      const mark = document.createElement("mark");
      mark.className = span.kind === "confirmed" ? "confirmed-highlight" : "vague-highlight";
      if (span.span_id) {
        mark.dataset.spanId = span.span_id;
      }
      mark.textContent = chars.slice(start, end).join("");
      if (span.reason) {
        mark.title = span.reason;
      }
      verbatimDisplay.appendChild(mark);
      cursor = end;
    }

    if (cursor < chars.length) {
      verbatimDisplay.appendChild(document.createTextNode(chars.slice(cursor).join("")));
    }
  }

  function focusQuoteSpan(spanId) {
    if (!spanId) return;
    const target = verbatimDisplay.querySelector(`mark[data-span-id="${CSS.escape(spanId)}"]`);
    if (!target) return;

    target.scrollIntoView({ behavior: "smooth", block: "center" });
    target.classList.remove("quote-pulse");
    // Force reflow so repeated clicks re-trigger the pulse animation
    void target.offsetWidth;
    target.classList.add("quote-pulse");
    window.setTimeout(() => {
      target.classList.remove("quote-pulse");
    }, 1400);
  }

  function attachQuoteSyncBehavior(li, spanId) {
    if (!spanId) return;
    li.classList.add("status-item-clickable");
    li.tabIndex = 0;
    li.setAttribute("role", "button");
    li.dataset.targetSpan = spanId;

    const trigger = () => focusQuoteSpan(spanId);
    li.addEventListener("click", trigger);
    li.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        trigger();
      }
    });
  }

  function renderStatusLists(data) {
    confirmedList.innerHTML = "";
    unclearList.innerHTML = "";
    missingList.innerHTML = "";

    const confirmed = data.confirmed || [];
    const unclear = data.unclear || [];
    const missing = data.missing || [];

    pillConfirmed.textContent = `${confirmed.length} Confirmed`;
    pillUnclear.textContent = `${unclear.length} Unclear`;
    pillMissing.textContent = `${missing.length} Missing`;
    summaryPills.classList.remove("hidden");

    if (confirmed.length === 0) {
      const li = document.createElement("li");
      li.className = "status-item status-item-confirmed";
      li.textContent = "No concrete scope, feature, timeline, or budget details confirmed.";
      confirmedList.appendChild(li);
    } else {
      for (const item of confirmed) {
        const li = document.createElement("li");
        li.className = "status-item status-item-confirmed";

        const topRow = document.createElement("div");
        topRow.className = "status-item-top";

        const left = document.createElement("div");
        const title = document.createElement("strong");
        title.textContent = `${item.dimension} (${item.label}): `;
        left.appendChild(title);

        const quote = document.createElement("span");
        quote.className = "quote-chip";
        quote.textContent = `"${item.quote}"`;
        left.appendChild(quote);

        topRow.appendChild(left);

        if (item.span_id) {
          const jump = document.createElement("span");
          jump.className = "jump-hint no-print";
          jump.textContent = "Locate ↗";
          topRow.appendChild(jump);
          attachQuoteSyncBehavior(li, item.span_id);
        }

        li.appendChild(topRow);
        confirmedList.appendChild(li);
      }
    }

    if (unclear.length === 0) {
      const li = document.createElement("li");
      li.className = "status-item status-item-unclear";
      li.textContent = "No vague terms flagged.";
      unclearList.appendChild(li);
    } else {
      for (const item of unclear) {
        const li = document.createElement("li");
        li.className = "status-item status-item-unclear";

        const topRow = document.createElement("div");
        topRow.className = "status-item-top";

        const quote = document.createElement("span");
        quote.className = "quote-chip";
        quote.textContent = `"${item.quote}"`;
        topRow.appendChild(quote);

        if (item.span_id) {
          const jump = document.createElement("span");
          jump.className = "jump-hint no-print";
          jump.textContent = "Locate ↗";
          topRow.appendChild(jump);
          attachQuoteSyncBehavior(li, item.span_id);
        }

        li.appendChild(topRow);

        const reason = document.createElement("span");
        reason.className = "item-reason";
        reason.textContent = item.reason;
        li.appendChild(reason);

        unclearList.appendChild(li);
      }
    }

    if (missing.length === 0) {
      const li = document.createElement("li");
      li.className = "status-item status-item-missing";
      li.textContent = "All 6 core brief dimensions are covered.";
      missingList.appendChild(li);
    } else {
      for (const item of missing) {
        const li = document.createElement("li");
        li.className = "status-item status-item-missing";

        const title = document.createElement("strong");
        title.textContent = `${item.dimension}: `;
        li.appendChild(title);

        const status = document.createElement("span");
        status.className = "quote-chip";
        status.textContent = item.status || "To be confirmed";
        li.appendChild(status);

        if (item.note) {
          const note = document.createElement("span");
          note.className = "item-reason";
          note.textContent = item.note;
          li.appendChild(note);
        }

        missingList.appendChild(li);
      }
    }
  }

  function renderDeliverables() {
    deliverablesList.innerHTML = "";
    deliverablesState.forEach((item, index) => {
      const li = document.createElement("li");
      li.className = "deliverable-row";

      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.checked = Boolean(item.checked);
      checkbox.ariaLabel = `Mark deliverable ${index + 1} complete`;
      checkbox.addEventListener("change", () => {
        deliverablesState[index].checked = checkbox.checked;
        input.classList.toggle("is-checked", checkbox.checked);
      });

      const input = document.createElement("input");
      input.type = "text";
      input.className = `inline-edit-input${item.checked ? " is-checked" : ""}`;
      input.value = item.text;
      input.ariaLabel = `Deliverable ${index + 1}`;
      input.addEventListener("input", () => {
        deliverablesState[index].text = input.value;
      });

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "btn-icon-remove no-print";
      removeBtn.title = "Remove deliverable";
      removeBtn.textContent = "×";
      removeBtn.addEventListener("click", () => {
        deliverablesState.splice(index, 1);
        renderDeliverables();
      });

      li.appendChild(checkbox);
      li.appendChild(input);
      li.appendChild(removeBtn);
      deliverablesList.appendChild(li);
    });
  }

  function renderQuestions() {
    questionsList.innerHTML = "";
    questionsState.forEach((qText, index) => {
      const li = document.createElement("li");
      li.className = "question-row";

      const num = document.createElement("span");
      num.className = "question-num";
      num.textContent = `${index + 1}.`;

      const input = document.createElement("input");
      input.type = "text";
      input.className = "inline-edit-input";
      input.value = qText;
      input.ariaLabel = `Client question ${index + 1}`;
      input.addEventListener("input", () => {
        questionsState[index] = input.value;
      });

      const removeBtn = document.createElement("button");
      removeBtn.type = "button";
      removeBtn.className = "btn-icon-remove no-print";
      removeBtn.title = "Remove question";
      removeBtn.textContent = "×";
      removeBtn.addEventListener("click", () => {
        questionsState.splice(index, 1);
        renderQuestions();
      });

      li.appendChild(num);
      li.appendChild(input);
      li.appendChild(removeBtn);
      questionsList.appendChild(li);
    });
  }

  function updateEngineBadge(data) {
    const statusMessage =
      data.status_message ||
      (data.engine === "ai" || data.engine === "adaption"
        ? "Live AI Mode"
        : "Deterministic Engine");

    engineBadge.textContent = statusMessage;
    engineBadge.classList.remove("hidden", "engine-badge-ai", "engine-badge-fallback");

    if (data.engine === "ai" || data.engine === "adaption") {
      engineBadge.classList.add("engine-badge-ai");
    } else if (data.ai_status === "fallback_no_key" || data.ai_status === "fallback_error") {
      engineBadge.classList.add("engine-badge-fallback");
    }
  }

  function extractCoreBriefFromTextarea(text, format) {
    let working = (text || "").trim();
    if (!working) return "";

    if (format === "email") {
      // Strip optional Email header block (Subject + greeting + intro line)
      const lines = working.split("\n");
      let startIdx = 0;
      if (lines[0] && lines[0].startsWith("Subject:")) {
        const briefIdx = lines.findIndex((l) => l.startsWith("PROJECT BRIEF"));
        if (briefIdx !== -1) {
          startIdx = briefIdx;
        } else {
          // Strip Subject / Hi / intro lines if user renamed header
          while (
            startIdx < lines.length &&
            (lines[startIdx].startsWith("Subject:") ||
              lines[startIdx].startsWith("Hi ") ||
              lines[startIdx].startsWith("Thank you for sharing") ||
              lines[startIdx].trim() === "")
          ) {
            startIdx++;
          }
        }
      }
      let endIdx = lines.length;
      const closingIdx = lines.findIndex((l) =>
        l.startsWith("Please let me know if any details need adjustment.")
      );
      if (closingIdx !== -1) {
        endIdx = closingIdx;
      } else {
        const bestIdx = lines.findIndex((l) => l.trim() === "Best regards,");
        if (bestIdx !== -1) endIdx = bestIdx;
      }
      working = lines.slice(startIdx, endIdx).join("\n").trim();
      return working;
    }

    // Strip WhatsApp bold/bullet markers back to canonical core lines
    return working
      .split("\n")
      .map((line) => {
        if (/^\*PROJECT BRIEF.*\*$/.test(line)) {
          return line.slice(1, -1);
        }
        const waMatch = line.match(/^•\s*\*([^*]+):\*\s*(.*)$/);
        if (waMatch) {
          return `- ${waMatch[1]}: ${waMatch[2]}`;
        }
        return line;
      })
      .join("\n")
      .trim();
  }

  function renderBriefForFormat(coreText, format) {
    const cleanCore = (coreText || "").trim();
    if (!cleanCore) return "";
    const typeLabel = TEMPLATE_LABELS[selectedProjectType] || "Website";

    if (format === "whatsapp") {
      return cleanCore
        .split("\n")
        .map((line) => {
          if (line.startsWith("PROJECT BRIEF")) return `*${line}*`;
          const match = line.match(/^- ([^:]+):\s*(.*)$/);
          if (match) return `• *${match[1]}:* ${match[2]}`;
          return line;
        })
        .join("\n");
    }

    // Email format
    return [
      `Subject: Project Brief Draft & Scope Confirmation — ${typeLabel}`,
      "",
      "Hi [Client Name],",
      "",
      "Thank you for sharing your request. Below is a structured summary of what is confirmed so far and what still needs confirmation:",
      "",
      cleanCore,
      "",
      "Please let me know if any details need adjustment.",
      "",
      "Best regards,",
      "[Your Name]",
    ].join("\n");
  }

  function formatBriefForExport() {
    const briefBody = draftBriefTextarea.value.trim();
    const delivItems = deliverablesState
      .filter((d) => d.text.trim())
      .map((d) => ({
        checked: Boolean(d.checked),
        text: d.text.trim(),
      }));

    if (exportFormat === "whatsapp") {
      const delivText = delivItems
        .map((d) => `• [${d.checked ? "x" : " "}] ${d.text}`)
        .join("\n");

      return delivText
        ? `${briefBody}\n\n*Deliverables Checklist:*\n${delivText}`
        : briefBody;
    }

    // Email format: insert deliverables before sign-off if present
    const delivText = delivItems
      .map((d) => `- [${d.checked ? "x" : " "}] ${d.text}`)
      .join("\n");

    if (!delivText) return briefBody;

    const closingMarker = "Please let me know if any details need adjustment.";
    if (briefBody.includes(closingMarker)) {
      return briefBody.replace(
        closingMarker,
        `DELIVERABLES CHECKLIST\n${delivText}\n\n${closingMarker}`
      );
    }

    return `${briefBody}\n\nDELIVERABLES CHECKLIST\n${delivText}`;
  }

  function formatQuestionsForExport() {
    const typeLabel = TEMPLATE_LABELS[selectedProjectType] || "Website";
    const numbered = questionsState
      .map((q) => q.trim())
      .filter(Boolean)
      .map((q, idx) => `${idx + 1}. ${q}`)
      .join("\n");

    if (exportFormat === "whatsapp") {
      return `*Quick Questions to Finalize Your ${typeLabel} Brief:*\n\n${numbered}`;
    }

    return [
      `Subject: Quick Questions to Finalize Your ${typeLabel} Brief`,
      "",
      "Hi [Client Name],",
      "",
      "To make sure we scope this accurately and avoid surprises, could you clarify the following points?",
      "",
      numbered,
      "",
      "Best regards,",
      "[Your Name]",
    ].join("\n");
  }

  async function copyToClipboard(text, button, defaultLabel) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
      } else {
        const temp = document.createElement("textarea");
        temp.value = text;
        temp.style.position = "fixed";
        temp.style.opacity = "0";
        document.body.appendChild(temp);
        temp.select();
        document.execCommand("copy");
        document.body.removeChild(temp);
      }
      button.textContent = "Copied!";
      button.classList.add("btn-copied");
      window.setTimeout(() => {
        button.textContent = defaultLabel;
        button.classList.remove("btn-copied");
      }, 1800);
    } catch {
      showError("Could not access clipboard. Please copy manually.");
    }
  }

  function syncPrintMirror() {
    printBriefMirror.textContent = draftBriefTextarea.value;
    const typeLabel = TEMPLATE_LABELS[selectedProjectType] || "Website";
    const modeLabel = engineBadge.textContent || "Deterministic Engine";
    printMetaLine.textContent = `Template: ${typeLabel} | ${modeLabel}`;
  }

  async function handleAnalyze() {
    if (isAnalyzing) return;
    clearError();
    const text = requestTextarea.value;
    if (!text.trim()) {
      showError("Please paste a client request or click 'Load Example' first.");
      requestTextarea.focus();
      return;
    }

    isAnalyzing = true;
    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Analyzing...";

    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          request_text: text,
          project_type: selectedProjectType,
          use_ai: useAiMode,
        }),
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Request failed (${response.status})`);
      }

      const data = await response.json();

      const spans = data.highlight_spans || data.vague_spans || [];
      renderVerbatimText(data.original_text || text, spans);
      setLockedMode(true);
      updateEngineBadge(data);

      renderStatusLists(data);
      baseBriefCore = (data.draft_brief && data.draft_brief.text) || "";
      draftBriefTextarea.value = renderBriefForFormat(baseBriefCore, exportFormat);
      deliverablesState = (data.deliverables || []).map((d) => ({
        id: d.id,
        text: d.text,
        checked: Boolean(d.checked),
      }));
      renderDeliverables();

      questionsState = [...(data.questions || [])];
      renderQuestions();
      syncPrintMirror();

      emptyOutput.classList.add("hidden");
      outputContent.classList.remove("hidden");
    } catch (err) {
      showError(err.message || "Something went wrong while analyzing the request.");
    } finally {
      isAnalyzing = false;
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = "Analyze Request";
    }
  }

  projectTypeBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      selectedProjectType = btn.getAttribute("data-project-type") || "website";
      updateSegmentedGroup(projectTypeBtns, "data-project-type", selectedProjectType);
      requestTextarea.placeholder = `Paste a ${TEMPLATE_LABELS[selectedProjectType]} client message here (e.g., "${EXAMPLES[selectedProjectType]}")...`;
    });
  });

  aiModeBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      useAiMode = btn.getAttribute("data-ai-mode") === "true";
      updateSegmentedGroup(aiModeBtns, "data-ai-mode", useAiMode);
    });
  });

  exportFormatBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const nextFormat = btn.getAttribute("data-export-format") || "whatsapp";
      if (nextFormat === exportFormat) return;
      if (draftBriefTextarea.value.trim()) {
        baseBriefCore = extractCoreBriefFromTextarea(draftBriefTextarea.value, exportFormat);
      }
      exportFormat = nextFormat;
      updateSegmentedGroup(exportFormatBtns, "data-export-format", exportFormat);
      questionsFormatLabel.textContent = exportFormat === "whatsapp" ? "WhatsApp" : "Email";
      if (baseBriefCore.trim()) {
        draftBriefTextarea.value = renderBriefForFormat(baseBriefCore, exportFormat);
        syncPrintMirror();
      }
    });
  });

  loadExampleBtn.addEventListener("click", () => {
    clearError();
    setLockedMode(false);
    requestTextarea.value = EXAMPLES[selectedProjectType] || EXAMPLES.website;
    requestTextarea.focus();
  });

  unlockBtn.addEventListener("click", () => {
    clearError();
    setLockedMode(false);
    requestTextarea.focus();
  });

  analyzeBtn.addEventListener("click", handleAnalyze);

  requestTextarea.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      handleAnalyze();
    }
  });

  draftBriefTextarea.addEventListener("input", () => {
    baseBriefCore = extractCoreBriefFromTextarea(draftBriefTextarea.value, exportFormat);
    syncPrintMirror();
  });

  addDeliverableBtn.addEventListener("click", () => {
    deliverablesState.push({
      id: `deliv-${Date.now()}`,
      text: "New deliverable (to be confirmed)",
      checked: false,
    });
    renderDeliverables();
  });

  addQuestionBtn.addEventListener("click", () => {
    questionsState.push("Additional clarification question...");
    renderQuestions();
  });

  copyBriefBtn.addEventListener("click", () => {
    copyToClipboard(formatBriefForExport(), copyBriefBtn, "Copy Brief");
  });

  copyQuestionsBtn.addEventListener("click", () => {
    copyToClipboard(formatQuestionsForExport(), copyQuestionsBtn, "Copy Questions");
  });

  printPdfBtn.addEventListener("click", () => {
    syncPrintMirror();
    window.print();
  });
})();
