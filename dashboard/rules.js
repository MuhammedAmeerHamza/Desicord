(() => {
  const serverSelect = document.getElementById("selected-server");
  const status = document.getElementById("rules-status");
  const templateSelect = document.getElementById("rules-template");
  const titleInput = document.getElementById("rules-title");
  const channelSelect = document.getElementById("rules-channel");
  const rulesText = document.getElementById("rules-text");
  const bannerInput = document.getElementById("rules-banner-file");
  const bannerStatus = document.getElementById("rules-banner-status");
  const bannerImage = document.getElementById("rules-preview-image");
  const defaultBanner = document.getElementById("rules-preview-default");
  const replaceInput = document.getElementById("rules-replace");
  const saveButton = document.getElementById("rules-save");
  const sendButton = document.getElementById("rules-send");
  const removeButton = document.getElementById("rules-remove");
  const clearBannerButton = document.getElementById("rules-clear-banner");
  if (!serverSelect || !status || !templateSelect) return;

  let templates = {};
  let pendingBanner = null;
  let clearCustomBanner = false;
  let loadedGuild = "";
  let customBannerUrl = "";

  const endpoint = suffix => "/api/guilds/" + encodeURIComponent(serverSelect.value) + "/rules" + (suffix || "");
  const setStatus = (message, error = false) => {
    status.textContent = message;
    status.style.borderColor = error ? "#8b4c4c" : "";
    status.style.color = error ? "#ffd0d0" : "";
  };
  const parseResponse = async response => {
    let data = {};
    try { data = await response.json(); } catch (_) {}
    if (!response.ok) throw new Error(data.error || "Request failed");
    return data;
  };
  const setBusy = busy => {
    saveButton.disabled = busy;
    sendButton.disabled = busy;
    clearBannerButton.disabled = busy;
  };
  const setPreviewBanner = url => {
    if (customBannerUrl && customBannerUrl !== url) URL.revokeObjectURL(customBannerUrl);
    customBannerUrl = url || "";
    bannerImage.hidden = !url;
    defaultBanner.hidden = Boolean(url);
    if (url) bannerImage.src = url;
  };
  const renderPreview = () => {
    const title = titleInput.value.trim() || "COMMUNITY RULES";
    document.getElementById("rules-preview-title").textContent = title.toUpperCase();
    document.getElementById("rules-preview-heading").textContent = title;
    const selected = serverSelect.options[serverSelect.selectedIndex];
    document.getElementById("rules-preview-server").textContent = selected && selected.value ? selected.textContent : "Your Discord Server";
    const list = document.getElementById("rules-preview-list");
    list.replaceChildren();
    const lines = rulesText.value.split(/\r?\n/).map(line => line.trim()).filter(Boolean);
    for (const line of lines.slice(0, 20)) {
      const item = document.createElement("li");
      item.textContent = line;
      list.append(item);
    }
    if (!lines.length) {
      const item = document.createElement("li");
      item.textContent = "Your rules will appear here.";
      list.append(item);
    }
  };
  const useTemplate = key => {
    const template = templates[key];
    if (!template) return;
    titleInput.value = template.title;
    rulesText.value = template.rules.join("\n");
    renderPreview();
  };
  const loadSavedBanner = async () => {
    try {
      const response = await fetch(endpoint("/banner"), { credentials: "same-origin" });
      if (!response.ok) throw new Error("No custom banner");
      const blob = await response.blob();
      setPreviewBanner(URL.createObjectURL(blob));
      bannerStatus.textContent = "Your saved custom banner is active.";
    } catch (_) {
      setPreviewBanner("");
      bannerStatus.textContent = "Default Desicord banner will be used.";
    }
  };

  async function loadRules() {
    const guildId = serverSelect.value;
    if (!guildId || guildId === loadedGuild) return;
    const selectedOption = serverSelect.options[serverSelect.selectedIndex];
    if (selectedOption && selectedOption.dataset.botInstalled === "false") {
      loadedGuild = guildId;
      setStatus("Desicord is not installed in this server. Use the Add Desicord button above the server selector first.", true);
      channelSelect.replaceChildren();
      removeButton.disabled = true;
      return;
    }
    loadedGuild = guildId;
    pendingBanner = null;
    clearCustomBanner = false;
    bannerInput.value = "";
    setStatus("Loading rules settings for this server…");
    setBusy(true);
    removeButton.disabled = true;
    try {
      const response = await fetch(endpoint(""), { credentials: "same-origin" });
      const data = await parseResponse(response);
      templates = data.templates || {};
      templateSelect.replaceChildren();
      for (const [key, template] of Object.entries(templates)) {
        const option = document.createElement("option");
        option.value = key;
        option.textContent = template.name;
        templateSelect.append(option);
      }
      channelSelect.replaceChildren();
      const empty = document.createElement("option");
      empty.value = "";
      empty.textContent = data.channels.length ? "Choose a rules channel" : "No visible text channels — give Desicord View Channel permission";
      channelSelect.append(empty);
      for (const channel of data.channels) {
        const option = document.createElement("option");
        option.value = channel.id;
        option.textContent = "#" + channel.name + (channel.can_publish ? "" : " — missing: " + channel.missing_permissions.join(", "));
        option.disabled = !channel.can_publish;
        channelSelect.append(option);
      }
      const saved = data.rules;
      templateSelect.value = saved.template_key;
      titleInput.value = saved.title;
      rulesText.value = (saved.rules || []).join("\n");
      channelSelect.value = saved.channel_id || "";
      replaceInput.checked = saved.replace_existing !== false;
      removeButton.disabled = !saved.message_id;
      await loadSavedBanner();
      renderPreview();
      if (!data.channels.length) {
        setStatus("No text channels are visible to Desicord. Give the bot role View Channel permission on the channel or its category, then refresh.", true);
      } else if (saved.message_id) {
        setStatus("A rules message is currently pinned. Publishing with Replace old rules enabled will replace it.");
      } else {
        setStatus("Draft loaded for " + data.guild_name + ". Channels missing required permissions are listed but disabled; grant the permissions shown beside them.", false);
      }
    } catch (error) {
      setStatus("Could not load rules settings: " + error.message, true);
    } finally {
      setBusy(false);
    }
  }

  async function saveDraft() {
    if (!serverSelect.value) throw new Error("Select a Discord server first.");
    if (pendingBanner) {
      const form = new FormData();
      form.append("banner", pendingBanner);
      const upload = await fetch(endpoint("/banner"), {
        method: "POST", credentials: "same-origin", body: form
      });
      await parseResponse(upload);
      pendingBanner = null;
      clearCustomBanner = false;
      bannerStatus.textContent = "Custom banner uploaded and saved.";
    } else if (clearCustomBanner) {
      const clear = await fetch(endpoint("/banner"), { method: "DELETE", credentials: "same-origin" });
      await parseResponse(clear);
      clearCustomBanner = false;
      bannerStatus.textContent = "Default Desicord banner will be used.";
    }
    const payload = {
      template_key: templateSelect.value,
      title: titleInput.value.trim(),
      rules: rulesText.value.split(/\r?\n/).map(line => line.trim()).filter(Boolean),
      channel_id: channelSelect.value,
      replace_existing: replaceInput.checked
    };
    const response = await fetch(endpoint(""), {
      method: "PUT", credentials: "same-origin",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
    });
    const data = await parseResponse(response);
    return data.rules;
  }

  templateSelect.addEventListener("change", () => useTemplate(templateSelect.value));
  [titleInput, rulesText].forEach(element => element.addEventListener("input", renderPreview));
  bannerInput.addEventListener("change", () => {
    const file = bannerInput.files && bannerInput.files[0];
    if (!file) return;
    if (file.size > 4 * 1024 * 1024) {
      bannerInput.value = "";
      setStatus("That image is larger than 4 MB. Choose a smaller banner.", true);
      return;
    }
    if (!["image/png", "image/jpeg", "image/webp"].includes(file.type)) {
      bannerInput.value = "";
      setStatus("Choose a PNG, JPG or WEBP image.", true);
      return;
    }
    pendingBanner = file;
    clearCustomBanner = false;
    setPreviewBanner(URL.createObjectURL(file));
    bannerStatus.textContent = file.name + " (not uploaded yet — save or publish to use it).";
  });
  clearBannerButton.addEventListener("click", () => {
    pendingBanner = null;
    bannerInput.value = "";
    clearCustomBanner = true;
    setPreviewBanner("");
    bannerStatus.textContent = "Default Desicord banner selected. Save or publish to apply it.";
  });

  saveButton.addEventListener("click", async () => {
    setBusy(true);
    setStatus("Saving rules draft…");
    try {
      await saveDraft();
      setStatus("Rules draft saved for this server. It has not been posted to Discord yet.");
    } catch (error) {
      setStatus("Could not save draft: " + error.message, true);
    } finally {
      setBusy(false);
    }
  });

  sendButton.addEventListener("click", async () => {
    setBusy(true);
    setStatus("Saving your rules and publishing to Discord…");
    try {
      await saveDraft();
      const response = await fetch(endpoint("/send"), {
        method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ replace_existing: replaceInput.checked })
      });
      const result = await parseResponse(response);
      removeButton.disabled = false;
      setStatus("Success! Rules were sent and pinned in the selected Discord channel. New members will see this same pinned post; no repeated messages are sent.");
    } catch (error) {
      setStatus("Rules were not published: " + error.message, true);
    } finally {
      setBusy(false);
    }
  });

  removeButton.addEventListener("click", async () => {
    if (!serverSelect.value || !window.confirm("Remove the currently published Desicord rules message from Discord?")) return;
    setBusy(true);
    setStatus("Removing the pinned rules message…");
    try {
      const response = await fetch(endpoint("/message"), { method: "DELETE", credentials: "same-origin" });
      await parseResponse(response);
      removeButton.disabled = true;
      setStatus("The published Desicord rules message was removed. Your saved draft and banner are still available.");
    } catch (error) {
      setStatus("Could not remove the rules message: " + error.message, true);
    } finally {
      setBusy(false);
    }
  });

  serverSelect.addEventListener("change", () => { loadedGuild = ""; loadRules(); });
  const observer = new MutationObserver(() => { if (serverSelect.value && serverSelect.value !== loadedGuild) loadRules(); });
  observer.observe(serverSelect, { childList: true });
  if (serverSelect.value) loadRules();
})();
