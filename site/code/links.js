// The links in design.js at the top of the page, and the Clips button, which plays the clips there one at a time.

import { CLIPS, LINKS } from "../design.js";
import { svg } from "./charts/svg.js";
import { clipPlayer } from "./logic.js";
import { LOGOS } from "./logos.js";
import { el, outsideLink } from "./parts.js";
import { openPopup } from "./popup.js";

export function drawLinks() {
  const links = Object.entries(LINKS).map(([name, url]) => {
    const link = outsideLink(name, url);
    const logo = LOGOS[link.hostname.replace(/^www\./, "")];
    if (logo) link.prepend(svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { d: logo })));
    return link;
  });
  const clips = CLIPS.map((clip) => ({ ...clip, ...clipPlayer(clip.url, location.hostname) }));
  for (const { src, url } of clips) {
    if (!src) console.error(`design.js: can't play ${url}. Use the link of a Twitch clip, a YouTube video or an X post.`);
  }
  const playable = clips.filter(({ src }) => src);
  if (playable.length) links.push(clipsButton(playable));

  const row = document.getElementById("links");
  row.replaceChildren(...links);
  row.hidden = !links.length;
}

// nothing loads from Twitch, YouTube or X until it's pressed, and closing the popup stops the clip
function clipsButton(clips) {
  const button = el("button", { type: "button", id: "clips-button", textContent: "Clips" });
  button.addEventListener("click", () => {
    const box = el("div", { className: "clip" });
    playClip(clips, 0, box);
    openPopup("Clips", button, box);
  });
  return button;
}

function playClip(clips, i, box) {
  const { title, url, site, src } = clips[i];
  const frame = el("iframe", { title: title || `Clip on ${site}`, allow: "autoplay; fullscreen", src });
  const go = (words, step) => {
    const to = (i + step + clips.length) % clips.length;
    return el("button", { type: "button", textContent: words, onclick: () => playClip(clips, to, box) });
  };
  const steps = clips.length > 1 ? [go("Back", -1), `${i + 1} of ${clips.length}`, go("Next", 1)] : [];
  const row = el("div", { className: "clip-row" }, ...steps, outsideLink(`Watch on ${site}`, url));
  box.replaceChildren(el("h5", { textContent: title ?? "" }), frame, row);
}
