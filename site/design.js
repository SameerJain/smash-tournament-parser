// How the site looks, and your links and clips. Change a line, save, and reload the page. Colors are in theme.css.

// "new" has a band of color across the top, big numbers and no boxes. "classic" has every card in a box.
// both show the same cards and numbers
export const DESIGN = "new";

// one set of colors for every page: "blue", "green", "teal", "purple", "red", "orange", "black", or "paper", which is
// cream with a book's letters. empty gives each game a color of its own. both designs can have any of them
export const THEME = "";

// your pages, as buttons at the top. Discord, Twitch, YouTube, X and Instagram get their logo
export const LINKS = {
  // "Discord": "https://discord.gg/your-invite",
  // "Twitch": "https://www.twitch.tv/your-channel",
};

// clips to watch on the site, from Twitch, YouTube or X. the ones each update finds on your Twitch channel come first,
// and these go after them. "first: true" puts one ahead of them all. with no clips there's no Clips button.
// for the channel, see [clips] in config.toml
export const CLIPS = [
  // { title: "Game 5, last stock", url: "https://www.twitch.tv/your-channel/clip/TheClipsName", first: true },
];

// links of found clips to leave out. nobody checks new ones before they show, so look through them now and then
export const HIDDEN_CLIPS = [
  // "https://www.twitch.tv/your-channel/clip/TheClipsName",
];
