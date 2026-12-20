(() => {
  const EXAMPLE_TEXT = "Build a modern website quickly.";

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

  const confirmedList = document.getElementById("confirmed-list");
  const unclearList = document.getElementById("unclear-list");
  const missingList = document.getElementById("missing-list");

  const draftBriefTextarea = document.getElementById("draft-brief-textarea");
  const deliverablesList = document.getElementById("deliverables-list");
  const addDeliverableBtn = document.getElementById("add-deliverable-btn");

  const questionsList = document.getElementById("questions-list");
  const addQuestionBtn = document.getElementById("add-question-btn");

  const copyBriefBtn = document.getElementById("copy-brief-btn");
  const copyQuestionsBtn = document.getElementById("copy-questions-btn");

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

  function renderVerbatimText(originalText, vagueSpans) {
    verbatimDisplay.innerHTML = "";
    const spans = Array.isArray(vagueSpans) ? vagueSpans : [];
    let cursor = 0;

    for (const span of spans) {
      const start = Number(span.start);
      const end = Number(span.end);
      if (Number.isNaN(start) || Number.isNaN(end) || start < cursor || end > originalText.length) {
        continue;
      }
      if (start > cursor) {
        verbatimDisplay.appendChild(document.createTextNode(originalText.slice(cursor, start)));
      }
      const mark = document.createElement("mark");
      mark.className = "vague-highlight";
      mark.textContent = originalText.slice(start, end);
      if (span.reason) {
        mark.title = span.reason;
      }
      verbatimDisplay.appendChild(mark);
      cursor = end;
    }

    if (cursor < originalText.length) {
      verbatimDisplay.appendChild(document.createTextNode(originalText.slice(cursor)));
    }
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

        const title = document.createElement("strong");
        title.textContent = `${item.dimension} (${item.label}): `;
        li.appendChild(title);

        const quote = document.createElement("span");
        quote.className = "quote-chip";
        quote.textContent = `"${item.quote}"`;
        li.appendChild(quote);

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

        const quote = document.createElement("span");
        quote.className = "quote-chip";
        quote.textContent = `"${item.quote}"`;
        li.appendChild(quote);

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
      removeBtn.className = "btn-icon-remove";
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
      removeBtn.className = "btn-icon-remove";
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

  async function handleAnalyze() {
    clearError();
    const text = requestTextarea.value;
    if (!text.trim()) {
      showError("Please paste a client request or click 'Load Example' first.");
      requestTextarea.focus();
      return;
    }

    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "Analyzing...";

    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ request_text: text }),
      });

      if (!response.ok) {
        const errData = await response.json().catch(() => ({}));
        throw new Error(errData.detail || `Request failed (${response.status})`);
      }

      const data = await response.json();

      renderVerbatimText(data.original_text || text, data.vague_spans || []);
      setLockedMode(true);

      engineBadge.textContent =
        data.engine === "adaption" ? "Engine: Adaption AI" : "Engine: Local Deterministic";
      engineBadge.classList.remove("hidden");

      renderStatusLists(data);
      draftBriefTextarea.value = (data.draft_brief && data.draft_brief.text) || "";
      deliverablesState = (data.deliverables || []).map((d) => ({
        id: d.id,
        text: d.text,
        checked: Boolean(d.checked),
      }));
      renderDeliverables();

      questionsState = [...(data.questions || [])];
      renderQuestions();

      emptyOutput.classList.add("hidden");
      outputContent.classList.remove("hidden");
    } catch (err) {
      showError(err.message || "Something went wrong while analyzing the request.");
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = "Analyze Request";
    }
  }

  loadExampleBtn.addEventListener("click", () => {
    clearError();
    setLockedMode(false);
    requestTextarea.value = EXAMPLE_TEXT;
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
    const briefBody = draftBriefTextarea.value.trim();
    const delivLines = deliverablesState
      .filter((d) => d.text.trim())
      .map((d) => `- [${d.checked ? "x" : " "}] ${d.text.trim()}`);
    const fullBrief =
      delivLines.length > 0
        ? `${briefBody}\n\nDELIVERABLES CHECKLIST\n${delivLines.join("\n")}`
        : briefBody;
    copyToClipboard(fullBrief, copyBriefBtn, "Copy Brief");
  });

  copyQuestionsBtn.addEventListener("click", () => {
    const numbered = questionsState
      .map((q) => q.trim())
      .filter(Boolean)
      .map((q, idx) => `${idx + 1}. ${q}`)
      .join("\n");
    copyToClipboard(numbered, copyQuestionsBtn, "Copy Questions");
  });
})();
