/* ==========================================================================
   AI Shop — Chat frontend logic
   Handles: sending messages, rendering bubbles/product cards, typing
   indicator, auto-resize textarea, suggestions, copy button, new/clear chat.
   ========================================================================== */
(function () {
  "use strict";

  const chatBody = document.getElementById("chatBody");
  const chatInput = document.getElementById("chatInput");
  const sendBtn = document.getElementById("sendBtn");
  const typingIndicator = document.getElementById("typingIndicator");
  const clearChatBtn = document.getElementById("clearChatBtn");
  const newChatBtn = document.getElementById("newChatBtn");
  const themeToggle = document.getElementById("themeToggle");
  const themeIcon = document.getElementById("themeIcon");

  const CONFIG = window.CHAT_CONFIG || {};
  let isSending = false;

  // ---------------------------------------------------------------- utils
  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function scrollToBottom() {
    chatBody.scrollTo({ top: chatBody.scrollHeight, behavior: "smooth" });
  }

  function removeWelcomeBlock() {
    const welcome = chatBody.querySelector(".welcome-block");
    if (welcome) welcome.remove();
  }

  function formatCurrency(value) {
    return "$" + Number(value).toFixed(2);
  }

  // ---------------------------------------------------------------- render
  function appendUserMessage(text) {
    removeWelcomeBlock();
    const row = document.createElement("div");
    row.className = "msg-row msg-user";
    row.innerHTML = `
      <div class="msg-bubble bubble-user">${escapeHtml(text).replace(/\n/g, "<br>")}</div>
      <div class="msg-avatar avatar-user"><i class="bi bi-person-fill"></i></div>
    `;
    chatBody.appendChild(row);
    scrollToBottom();
  }

  function appendAssistantMessage(text, products, isError) {
    removeWelcomeBlock();
    const row = document.createElement("div");
    row.className = "msg-row msg-assistant";

    const bubbleClass = isError ? "bubble-assistant error-bubble" : "bubble-assistant";
    const productsHtml = (products && products.length)
      ? `<div class="product-card-row">${products.map(renderProductCard).join("")}</div>`
      : "";

    row.innerHTML = `
      <div class="msg-avatar avatar-ai"><i class="bi bi-robot"></i></div>
      <div class="msg-col">
        <div class="msg-bubble ${bubbleClass}">
          ${escapeHtml(text).replace(/\n/g, "<br>")}
          <button class="copy-btn" title="Copy"><i class="bi bi-clipboard"></i></button>
        </div>
        ${productsHtml}
      </div>
    `;
    chatBody.appendChild(row);
    bindCopyButton(row.querySelector(".copy-btn"), text);
    scrollToBottom();
  }

  function renderProductCard(p) {
    const discountBadge = p.discount_percent
      ? `<span class="pc-badge">-${p.discount_percent}%</span>` : "";
    const priceHtml = p.discount_price
      ? `<span class="pc-price-old">${formatCurrency(p.price)}</span><span class="pc-price">${formatCurrency(p.discount_price)}</span>`
      : `<span class="pc-price">${formatCurrency(p.price)}</span>`;
    const stockClass = p.in_stock ? "" : "pc-stock-out";

    return `
      <div class="product-card">
        ${discountBadge}
        <div class="pc-image"><img src="${p.image_url}" alt="${escapeHtml(p.name)}" loading="lazy"></div>
        <div class="pc-body">
          <div class="pc-category">${escapeHtml(p.category)}</div>
          <div class="pc-name">${escapeHtml(p.name)}</div>
          <div class="pc-rating"><i class="bi bi-star-fill"></i> ${p.rating} <span class="pc-reviews">(${p.review_count})</span></div>
          <p class="pc-desc">${escapeHtml(p.description).slice(0, 90)}${p.description.length > 90 ? "…" : ""}</p>
          <div class="pc-price-row">
            <div>${priceHtml}</div>
            <span class="pc-stock ${stockClass}">${escapeHtml(p.stock_label)}</span>
          </div>
          <a href="${p.url}" class="pc-btn">View details</a>
        </div>
      </div>
    `;
  }

  function bindCopyButton(button, text) {
    if (!button) return;
    button.addEventListener("click", () => {
      navigator.clipboard.writeText(text).then(() => {
        const icon = button.querySelector("i");
        icon.className = "bi bi-check2";
        setTimeout(() => (icon.className = "bi bi-clipboard"), 1500);
      });
    });
  }

  function showTyping() {
    typingIndicator.style.display = "flex";
    chatBody.parentElement.scrollTop = chatBody.parentElement.scrollHeight;
    scrollToBottom();
  }
  function hideTyping() {
    typingIndicator.style.display = "none";
  }

  // ---------------------------------------------------------------- send
  async function sendMessage(text) {
    if (!text || isSending) return;
    isSending = true;
    sendBtn.disabled = true;

    appendUserMessage(text);
    chatInput.value = "";
    autoResize();
    showTyping();

    try {
      const response = await fetch(CONFIG.sendUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
        },
        body: JSON.stringify({ message: text }),
      });

      const data = await response.json();
      hideTyping();

      if (!response.ok) {
        appendAssistantMessage(data.error || "Something went wrong. Please try again.", [], true);
      } else {
        appendAssistantMessage(data.reply, data.products || [], data.was_error);
      }
    } catch (err) {
      hideTyping();
      appendAssistantMessage(
        "I couldn't reach the server. Please check your connection and try again.",
        [],
        true
      );
    } finally {
      isSending = false;
      sendBtn.disabled = false;
      chatInput.focus();
    }
  }

  function getCsrfToken() {
    // Prefer the cookie (works even after session rotation) with template fallback.
    const match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? match[1] : CONFIG.csrfToken;
  }

  // ---------------------------------------------------------------- input UX
  function autoResize() {
    chatInput.style.height = "auto";
    chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
  }

  chatInput.addEventListener("input", autoResize);

  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage(chatInput.value.trim());
    }
  });

  sendBtn.addEventListener("click", () => sendMessage(chatInput.value.trim()));

  document.querySelectorAll(".suggestion-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      sendMessage(chip.dataset.question);
    });
  });

  // ---------------------------------------------------------------- header actions
  async function clearChat() {
    try {
      await fetch(CONFIG.clearUrl, {
        method: "POST",
        headers: { "X-CSRFToken": getCsrfToken() },
      });
    } finally {
      window.location.reload();
    }
  }

  clearChatBtn?.addEventListener("click", () => {
    if (confirm("Clear this conversation? This can't be undone.")) clearChat();
  });
  newChatBtn?.addEventListener("click", () => {
    clearChat();
  });

  function setTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("ai-shop-theme", theme);
    if (themeIcon) {
      themeIcon.className = theme === "dark" ? "bi bi-sun-fill" : "bi bi-moon-fill";
    }
  }

  themeToggle?.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
    setTheme(current);
  });

  const savedTheme = localStorage.getItem("ai-shop-theme");
  if (savedTheme) {
    setTheme(savedTheme);
  }

  // ---------------------------------------------------------------- init
  // Bind copy buttons for messages rendered server-side on initial page load.
  document.querySelectorAll(".msg-assistant .copy-btn").forEach((btn) => {
    const bubble = btn.closest(".msg-bubble");
    const text = bubble ? bubble.textContent.trim() : "";
    bindCopyButton(btn, text);
  });

  scrollToBottom();
  chatInput.focus();
})();
