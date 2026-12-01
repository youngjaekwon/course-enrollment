import { showToast } from "../js/toast.js";

const pageUrl = document.querySelector('link[rel="canonical"]').href;
const description = document.getElementById("course-description");
const more = document.querySelector("[data-more]");
const tocLinks = [...document.querySelectorAll("[data-toc] a")];

async function share() {
  if (navigator.share) {
    try {
      await navigator.share({ title: document.title, url: pageUrl });
      return;
    } catch (error) {
      if (error.name === "AbortError") {
        return;
      }
    }
  }
  try {
    await navigator.clipboard.writeText(pageUrl);
    showToast("교육 주소를 복사했습니다.");
  } catch {
    showToast("주소를 복사하지 못했습니다. 주소창의 주소를 복사해 주세요.", { kind: "error" });
  }
}

function collapseLongDescription() {
  description.toggleAttribute("data-collapsed", true);
  if (description.scrollHeight > description.clientHeight) {
    more.hidden = false;
  } else {
    description.toggleAttribute("data-collapsed", false);
  }
}

function toggleDescription() {
  const expanded = more.getAttribute("aria-expanded") !== "true";
  more.setAttribute("aria-expanded", String(expanded));
  description.toggleAttribute("data-collapsed", !expanded);
  more.querySelector("[data-more-label]").textContent = expanded ? "접기" : "더 보기";
}

function markCurrentSection() {
  const current = tocLinks.find((link) => link.hash === location.hash) ?? tocLinks[0];
  for (const link of tocLinks) {
    if (link === current) {
      link.setAttribute("aria-current", "true");
    } else {
      link.removeAttribute("aria-current");
    }
  }
}

for (const button of document.querySelectorAll("[data-share]")) {
  button.addEventListener("click", share);
}
more.addEventListener("click", toggleDescription);
window.addEventListener("hashchange", markCurrentSection);
collapseLongDescription();
markCurrentSection();
