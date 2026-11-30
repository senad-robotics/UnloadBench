"use strict";

const languageLinks = Array.from(document.querySelectorAll("[data-lang]"));
const translationFields = [
  ["data-zh", "textContent"],
  ["data-zh-href", "href"],
  ["data-zh-alt", "alt"],
  ["data-zh-aria", "aria-label"]
];
const translations = translationFields.flatMap(([source, target]) =>
  Array.from(document.querySelectorAll("[" + source + "]"), element => ({
    element, target,
    en: target === "textContent" ? element.textContent : element.getAttribute(target),
    zh: element.getAttribute(source)
  }))
);
const originalTitle = document.title;
const storageKey = "unloadbench-language";

function savedLanguage() {
  try { return localStorage.getItem(storageKey); }
  catch { return null; }
}
function currentLanguage() {
  const requested = new URL(location.href).searchParams.get("lang");
  return (requested || savedLanguage()) === "zh-CN" ? "zh-CN" : "en";
}
function renderLanguage() {
  const lang = currentLanguage();
  const chinese = lang === "zh-CN";
  document.documentElement.lang = lang;
  document.title = chinese ? "UnloadBench · 机器人卡车卸货与托盘拆垛" : originalTitle;
  translations.forEach(({element, target, en, zh}) => {
    const value = chinese ? zh : en;
    if (target === "textContent") element.textContent = value;
    else element.setAttribute(target, value);
  });
  languageLinks.forEach(link => {
    if (link.dataset.lang === lang) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
    const url = new URL(location.href);
    url.searchParams.set("lang", link.dataset.lang);
    link.href = url.href;
  });
  document.getElementById("copy-status").textContent = "";
}
languageLinks.forEach(link => link.addEventListener("click", event => {
  if (event.button !== 0 || event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
  event.preventDefault();
  const lang = link.dataset.lang;
  const url = new URL(location.href);
  url.searchParams.set("lang", lang);
  history.pushState(null, "", url);
  try { localStorage.setItem(storageKey, lang); } catch {}
  renderLanguage();
}));
window.addEventListener("popstate", renderLanguage);
renderLanguage();

const copyButton = document.getElementById("copy-citation");
copyButton.hidden = false;
copyButton.addEventListener("click", async () => {
  const citation = document.getElementById("bibtex");
  const status = document.getElementById("copy-status");
  const chinese = currentLanguage() === "zh-CN";
  try {
    await navigator.clipboard.writeText(citation.textContent);
    status.textContent = chinese ? "已复制引用。" : "Citation copied.";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(citation);
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    status.textContent = chinese ? "已选中引用，可使用系统复制命令。" : "Citation selected. Use your device’s copy command.";
  }
});
