"use strict";
const $ = (selector) => document.querySelector(selector);
const categories = $("#categories"), subjects = $("#subjects");
const items = Array.from(document.querySelectorAll("article"), item => ({
  item, category: item.dataset.category, names: JSON.parse(item.dataset.subjects),
  search: item.dataset.search.toLowerCase(),
}));
let category = "", subject = "";

function selectCategory(value) {
  category = value;
  subject = "";
  const names = new Set(items.filter(i => i.category === value).flatMap(i => i.names));
  subjects.hidden = !names.size;
  subjects.replaceChildren();
  if (!names.size) return;
  for (const name of ["", ...names]) {
    const button = document.createElement("button");
    button.value = name;
    button.textContent = name || "全部";
    subjects.append(button);
  }
}

function update() {
  const words = $("input").value.trim().toLowerCase().replace(/[()（）]/g, "").split(/\s+/);
  let total = 0;
  for (const { item, category: group, names, search } of items) {
    item.hidden = (category && category !== group) || (subject && !names.includes(subject)) ||
      !words.every(word => search.includes(word) || search.replace(/[\s()（）]/g, "").includes(word));
    if (!item.hidden) total++;
  }
  for (const b of categories.children) b.setAttribute("aria-pressed", b.value === category);
  for (const b of subjects.children) b.setAttribute("aria-pressed", b.value === subject);
  $("[role=status]").textContent = "共 " + total + " 本";
  $("#empty").hidden = total > 0;
}
$("form").onsubmit = (event) => event.preventDefault();
$("input").oninput = update;
categories.onclick = e => {
  if (e.target.tagName !== "BUTTON") return;
  selectCategory(e.target.value);
  update();
};
subjects.onclick = e => {
  if (e.target.tagName !== "BUTTON") return;
  subject = e.target.value;
  update();
};
$("#empty button").onclick = () => {
  $("input").value = "";
  selectCategory("");
  update();
  $("input").focus();
};
$("#copy").onclick = async () => {
  const url = $("#source").href;
  try {
    await navigator.clipboard.writeText(url);
    $("#copy").textContent = "已复制";
    setTimeout(() => { $("#copy").textContent = "复制仓库链接"; }, 2200);
  } catch {
    window.prompt("复制仓库链接", url);
  }
};
update();

for (const button of document.querySelectorAll(".passcode")) {
  button.onclick = async () => {
    try {
      await navigator.clipboard.writeText(button.value);
      button.textContent = "已复制";
      setTimeout(() => { button.textContent = "提取码 " + button.value; }, 2000);
    } catch {
      window.prompt("复制提取码", button.value);
    }
  };
}
