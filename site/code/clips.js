// The Clips button and its window, which plays one clip at a time. The clips are the ones in design.js and the ones
// backend/clips.py found on Twitch.

import { CLIPS, HIDDEN_CLIPS } from "../design.js";
import { svg } from "./charts/svg.js";
import { clipOrder, clipPlayer } from "./logic.js";
import { el, outsideLink } from "./parts.js";
import { openPopup } from "./popup.js";

// drawn 24 by 24
const CLAPPER = "M2 10h20v12H2zM10 12.5v7l6-3.5zM2 8.5 1 5l4-1 2 3.2zM9 6.7 7 3.5l4-1 2 3.2zM15 5.2 13 2l4-1 2 3.2z";
const ARROW_LEFT = "M13 1 2 12l11 11 3.5-3.5L11.5 14.5H22v-5H11.5l5-5z";
const ARROW_RIGHT = "M11 1l11 11-11 11-3.5-3.5 5-5H2v-5h10.5l-5-5z";

const drawing = (d) =>
  svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { d, "fill-rule": "evenodd" }));

// the button, or null when there's nothing to play. nothing loads from Twitch, YouTube or X until it's pressed
export function clipsButton(found = []) {
  const clips = clipOrder(CLIPS, found, HIDDEN_CLIPS).map((clip) => ({
    ...clip,
    ...clipPlayer(clip.url, location.hostname),
  }));
  for (const { src, url } of clips) {
    if (!src)
      console.error(`design.js: can't play ${url}. Use the link of a Twitch clip, a YouTube video or an X post.`);
  }
  const playable = clips.filter(({ src }) => src);
  if (!playable.length) return null;
  const button = el("button", { type: "button", id: "clips-button" }, drawing(CLAPPER), "Clips");
  button.addEventListener("click", () => openClips(playable, button));
  return button;
}

function openClips(clips, button) {
  let current = 0;
  const title = el("b");
  title.setAttribute("aria-live", "polite");
  const player = el("div", { className: "clip-player" });
  const count = el("span");
  const source = outsideLink("", "");
  const back = arrow(ARROW_LEFT, "Previous clip", -1);
  const next = arrow(ARROW_RIGHT, "Next clip", 1);
  const steps = clips.length > 1 ? [back, count, next] : [];
  const box = el("div", { className: "clip" }, title, player, el("div", { className: "clip-row" }, ...steps, source));

  function arrow(shape, label, step) {
    const press = el("button", { type: "button", onclick: () => play(current + step) }, drawing(shape));
    press.setAttribute("aria-label", label);
    return press;
  }

  // a new frame each time, since changing one's address adds a step to the back button
  function play(number) {
    current = (number + clips.length) % clips.length;
    const clip = clips[current];
    title.textContent = clip.title ?? "";
    count.textContent = `${current + 1} of ${clips.length}`;
    source.textContent = `Watch on ${clip.site}`;
    source.href = clip.url;
    const name = clip.title || `Clip on ${clip.site}`;
    player.replaceChildren(el("iframe", { title: name, allow: "autoplay; fullscreen", src: clip.src }));
  }

  box.addEventListener("keydown", (event) => {
    if (event.key === "ArrowLeft") play(current - 1);
    if (event.key === "ArrowRight") play(current + 1);
  });
  play(0);
  openPopup("Clips", button, box);
  if (steps.length) next.focus();
}
