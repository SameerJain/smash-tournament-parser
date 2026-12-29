// The links in design.js at the top of the page, with the Clips button after them.

import { LINKS } from "../design.js";
import { svg } from "./charts/svg.js";
import { clipsButton } from "./clips.js";
import { LOGOS } from "./logos.js";
import { el, outsideLink } from "./parts.js";

export function drawLinks(foundClips) {
  const links = Object.entries(LINKS).map(([name, url]) => {
    const link = outsideLink(name, url);
    const host = link.hostname.replace(/^www\./, "");
    const logo = LOGOS[host];
    if (logo) link.prepend(svg("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" }, svg("path", { d: logo })));
    if (host === "twitch.tv") markLive(link);
    return link;
  });
  const button = clipsButton(foundClips);
  if (button) links.push(button);

  const row = document.getElementById("links");
  row.replaceChildren(...links);
  row.hidden = !links.length;
}

// Twitch keeps a small picture of every stream that's on, and sends a request for any other channel somewhere else. so
// this takes no key and almost nothing to download
async function markLive(link) {
  const channel = link.pathname.split("/")[1].toLowerCase();
  const picture = `https://static-cdn.jtvnw.net/previews-ttv/live_user_${channel}-80x45.jpg`;
  try {
    const { ok, redirected } = await fetch(picture, { method: "HEAD" });
    if (ok && !redirected) link.append(el("span", { className: "live-now", textContent: "Live now" }));
  } catch {
    // the link stays the way it was
  }
}
