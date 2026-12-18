"use strict";

async function connect() {
  const status = document.getElementById("status");
  const link = document.getElementById("sign-in");
  try {
    const response = await fetch("./portal-config.json", { cache: "no-store" });
    if (!response.ok) throw new Error("Configuration unavailable");
    const { origin } = await response.json();
    if (!origin) {
      status.textContent = "The review server has not been connected yet.";
      return;
    }
    const address = new URL(origin);
    if (address.protocol !== "https:" || address.origin !== origin) throw new Error("Invalid portal address");
    link.href = new URL("/login", address).href;
    link.hidden = false;
    status.textContent = "Use your assigned account to open the review workspace.";
  } catch {
    status.textContent = "The secure sign-in address is temporarily unavailable.";
  }
}
void connect();
