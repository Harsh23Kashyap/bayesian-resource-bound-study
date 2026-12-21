/// <reference types="vite/client" />
import "@fontsource-variable/manrope";
import "./notfound.css";

// The host serves this page for any missing path; with an absolute SITE_BASE the links go to the study's root.
const base = import.meta.env.BASE_URL;
if (base.startsWith("/")) {
  for (const a of document.querySelectorAll<HTMLAnchorElement>('a[href="./"]')) a.href = base;
}
