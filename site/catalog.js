"use strict";
const $ = (selector) => document.querySelector(selector);
const buttons = Array.from(document.querySelectorAll(".filters button"));
const items = Array.from(document.querySelectorAll("article"));
let selected = buttons[0];

function update() {
  const words = $("input").value.trim().toLowerCase().split(/\s+/);
  let total = 0;
  for (const item of items) {
    const { category, search } = item.dataset;
    item.hidden = (selected.value && selected.value !== category) ||
      !words.every((word) => search.toLowerCase().includes(word));
    if (!item.hidden) total++;
  }
  for (const button of buttons) button.setAttribute("aria-pressed", button === selected);
  $("[role=status]").textContent = "共 " + total + " 本";
  $("#empty").hidden = total > 0;
}
$("form").onsubmit = (event) => event.preventDefault();
$("input").oninput = update;
for (const button of buttons) button.onclick = () => {
  selected = button;
  update();
};
$("#empty button").onclick = () => {
  $("input").value = "";
  selected = buttons[0];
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
