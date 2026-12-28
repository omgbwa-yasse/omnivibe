import type { MetadataRoute } from "next";

/** Installable app (PWA): « Add to home screen » on phones, its own window on a computer. */
export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Omni",
    short_name: "Omni",
    description: "Omni : la gestion de votre organisation",
    id: "/",
    start_url: "/me",
    scope: "/",
    display: "standalone",
    orientation: "any",
    background_color: "#ffffff",
    theme_color: "#71639e",
    lang: "fr",
    categories: ["business", "productivity"],
    icons: [
      { src: "/pwa/icon-192.png", sizes: "192x192", type: "image/png", purpose: "any" },
      { src: "/pwa/icon-512.png", sizes: "512x512", type: "image/png", purpose: "any" },
      { src: "/pwa/maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
    shortcuts: [
      { name: "Applications", url: "/", icons: [{ src: "/pwa/icon-192.png", sizes: "192x192" }] },
      { name: "Recherche", url: "/search", icons: [{ src: "/pwa/icon-192.png", sizes: "192x192" }] },
    ],
  };
}
