(() => {
  const app = document.querySelector(".app");
  const gate = document.getElementById("auth-gate");
  const message = document.getElementById("auth-message");
  const serverSelect = document.querySelector(".server select");
  const userLabel = document.getElementById("dashboard-user");
  const loginButton = document.getElementById("discord-login");
  const logoutButton = document.getElementById("discord-logout");

  const showError = (text) => { message.textContent = text; message.hidden = false; };
  const loginUrl = "/login";

  loginButton.addEventListener("click", () => { window.location.href = loginUrl; });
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
    } catch (error) {
      gate.hidden = false;
      showError("Could not reach the dashboard backend. Please try again later.");
    }
  }
  start();
})();