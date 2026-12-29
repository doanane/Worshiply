/** The Worshiply website: guides, help and downloads. Change it here if the address changes. */
export const SITE = "https://worshiply.g0v.workers.dev";

/** The address of a page on the site, for example siteLink("/support"). */
export const siteLink = (page = "") => (page ? `${SITE}/#${page}` : SITE);

/** Open a page of the site in the browser. */
export function openSite(page = "") {
  window.open(siteLink(page), "_blank", "noopener,noreferrer");
}
