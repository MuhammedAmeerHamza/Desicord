(() => {
  const status = document.getElementById("config-status");
  const serverSelect = document.querySelector(".server select");
  const saveButton = document.getElementById("save-server-config");
  if (!status || !serverSelect || !saveButton) return;
  let loaded = false;
  const byId = id => document.getElementById(id);
  const setCheck = (id, value) => { byId(id).checked = Boolean(value); };
  const setValue = (id, value) => { byId(id).value = value ?? ""; };
  const addOptions = (id, items, selected, firstLabel) => {
    const select = byId(id);
    select.replaceChildren();
    const empty = document.createElement("option");
    empty.value = "";
    empty.textContent = firstLabel;
    select.append(empty);
    for (const item of items) {
      const option = document.createElement("option");
      option.value = item.id;
      option.textContent = item.name + (item.can_send === false ? " — bot cannot send here" : "");
      option.disabled = item.can_send === false;
      select.append(option);
    }
    select.value = selected || "";
  };
  async function loadConfig() {
    if (!serverSelect.value) return;
    loaded = false;
    const selectedOption = serverSelect.options[serverSelect.selectedIndex];
    if (selectedOption && selectedOption.dataset.botInstalled === "false") {
      status.textContent = "Desicord is not installed in this server. Use the Add Desicord button above the server selector first.";
      saveButton.disabled = true;
      return;
    }
    saveButton.disabled = false;
    status.textContent = "Loading this server's saved settings…";
    try {
      const response = await fetch("/api/guilds/" + encodeURIComponent(serverSelect.value) + "/config", {
        credentials: "same-origin"
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not load settings");
      const s = data.settings;
      addOptions("welcome-channel", data.channels, s.welcome.channel_id, "Choose welcome channel");
      addOptions("goodbye-channel", data.channels, s.goodbye.channel_id, "Choose goodbye channel");
      addOptions("logging-channel", data.channels, s.logging.channel_id, "Choose log channel");
      addOptions("level-channel", data.channels, s.leveling.level_up_channel_id, "Use current message channel");
      addOptions("autorole-role", data.roles, s.autorole.role_id, "Choose role to assign");
      setCheck("welcome-enabled", s.welcome.enabled);
      setValue("welcome-message", s.welcome.message);
      setCheck("goodbye-enabled", s.goodbye.enabled);
      setValue("goodbye-message", s.goodbye.message);
      setCheck("autorole-enabled", s.autorole.enabled);
      setCheck("automod-enabled", s.automod.enabled);
      setCheck("automod-invites", s.automod.invite_filter);
      setValue("automod-words", (s.automod.blocked_words || []).join(", "));
      setValue("automod-limit", s.automod.spam_limit);
      setValue("automod-window", s.automod.spam_window);
      setValue("automod-timeout", s.automod.timeout_minutes);
      setCheck("logging-enabled", s.logging.enabled);
      setCheck("logging-members", s.logging.member_events);
      setCheck("logging-messages", s.logging.message_events);
      setValue("level-message", s.leveling.level_up_message);
      status.textContent = "Loaded saved settings for " + data.guild_name + ".";
      loaded = true;
    } catch (error) {
      status.textContent = "Settings unavailable: " + error.message;
    }
  }
  serverSelect.addEventListener("change", loadConfig);
  saveButton.addEventListener("click", async () => {
    if (!loaded || !serverSelect.value) return;
    saveButton.disabled = true;
    status.textContent = "Saving settings…";
    const payload = {
      welcome: { enabled: byId("welcome-enabled").checked, channel_id: byId("welcome-channel").value, message: byId("welcome-message").value },
      goodbye: { enabled: byId("goodbye-enabled").checked, channel_id: byId("goodbye-channel").value, message: byId("goodbye-message").value },
      autorole: { enabled: byId("autorole-enabled").checked, role_id: byId("autorole-role").value },
      automod: { enabled: byId("automod-enabled").checked, invite_filter: byId("automod-invites").checked,
        blocked_words: byId("automod-words").value.split(",").map(x => x.trim()).filter(Boolean),
        spam_limit: Number(byId("automod-limit").value), spam_window: Number(byId("automod-window").value),
        timeout_minutes: Number(byId("automod-timeout").value) },
      logging: { enabled: byId("logging-enabled").checked, channel_id: byId("logging-channel").value,
        member_events: byId("logging-members").checked, message_events: byId("logging-messages").checked },
      leveling: { level_up_channel_id: byId("level-channel").value, level_up_message: byId("level-message").value }
    };
    try {
      const response = await fetch("/api/guilds/" + encodeURIComponent(serverSelect.value) + "/config", {
        method: "PUT", credentials: "same-origin",
        headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload)
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Save failed");
      status.textContent = "Saved. Desicord will use these settings for this server.";
      loaded = true;
    } catch (error) {
      status.textContent = "Could not save: " + error.message;
    } finally {
      saveButton.disabled = false;
    }
  });
  const observer = new MutationObserver(() => { if (serverSelect.value) loadConfig(); });
  observer.observe(serverSelect, { childList: true });
  if (serverSelect.value) loadConfig();
})();