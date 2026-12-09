(() => {
  const app = document.querySelector(".app");
  const gate = document.getElementById("auth-gate");
  const message = document.getElementById("auth-message");
  const serverSelect = document.querySelector(".server select");
  const userLabel = document.getElementById("dashboard-user");
  const loginButton = document.getElementById("discord-login");
  const logoutButton = document.getElementById("discord-logout");
  const botStatus = document.getElementById("bot-status");
  const botStatusDetail = document.getElementById("bot-status-detail");
  const memberCount = document.getElementById("member-count");
  const memberCountDetail = document.getElementById("member-count-detail");
  const roleCount = document.getElementById("role-count");
  const channelCount = document.getElementById("channel-count");

  const showError = (text) => { message.textContent = text; message.hidden = false; };
  const loginUrl = "/login";

  loginButton.addEventListener("click", () => { window.location.href = loginUrl; });
  serverSelect.addEventListener("change", loadSelectedServer);

  async function loadSelectedServer() {
    const guildId = serverSelect.value;
    if (!guildId) return;
    botStatus.textContent = "Checking…";
    memberCount.textContent = "—";
    roleCount.textContent = "—";
    channelCount.textContent = "Text channels: —";
    try {
      const response = await fetch("/api/guilds/" + encodeURIComponent(guildId) + "/overview", {
        credentials: "same-origin"
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "server_overview_failed");
      }
      botStatus.textContent = data.bot_connected ? "Online" : "Offline";
      botStatusDetail.textContent = "Connected to the selected server";
      memberCount.textContent = Number.isInteger(data.member_count)
        ? data.member_count.toLocaleString()
        : "Unavailable";
      memberCountDetail.textContent = "Live count reported by Discord";
      roleCount.textContent = Number.isInteger(data.role_count) ? data.role_count.toLocaleString() : "—";
      channelCount.textContent = "Text channels: " +
        (Number.isInteger(data.text_channel_count) ? data.text_channel_count.toLocaleString() : "—");
    } catch (error) {
      botStatus.textContent = "Unavailable";
      botStatusDetail.textContent = "Could not verify this server";
      memberCount.textContent = "—";
      memberCountDetail.textContent = "Server statistics could not be loaded";
    }
  }
  logoutButton.addEventListener("click", async () => {
    await fetch("/logout", { method: "POST", credentials: "same-origin" });
    window.location.reload();
  });

  async function start() {
    try {
      const meResponse = await fetch("/api/me", { credentials: "same-origin" });
      if (!meResponse.ok) {
        gate.hidden = false;
        return;
      }
      const me = await meResponse.json();
      if (!me.authenticated) {
        gate.hidden = false;
        return;
      }
      const guildResponse = await fetch("/api/guilds", { credentials: "same-origin" });
      if (!guildResponse.ok) {
        gate.hidden = false;
        showError("Your Discord session expired. Please sign in again.");
        return;
      }
      const data = await guildResponse.json();
      serverSelect.replaceChildren();
      if (!data.guilds.length) {
        const option = document.createElement("option");
        option.textContent = "No manageable servers with Desicord installed";
        option.value = "";
        serverSelect.append(option);
      } else {
        for (const guild of data.guilds) {
          const option = document.createElement("option");
          option.value = guild.id;
          option.textContent = guild.name;
          serverSelect.append(option);
        }
      }
      userLabel.textContent = me.user.username;
      gate.hidden = true;
      app.classList.add("ready");
      if (serverSelect.value) await loadSelectedServer();
    } catch (error) {
      gate.hidden = false;
      showError("Could not reach the dashboard backend. Please try again later.");
    }
  }
  start();
})();