import type { NextConfig } from "next";

const config: NextConfig = {
  // A second build folder (e.g. a production check next to the dev server) can be chosen with OMNI_NEXT_DIST.
  distDir: process.env.OMNI_NEXT_DIST || ".next",
  // outlet-orm is CommonJS and uses Node APIs (events, Buffer): keep it on the server, unbundled.
  serverExternalPackages: ["outlet-orm"],
  // Lets the dev server be opened as http://127.0.0.1:3000 as well as localhost.
  allowedDevOrigins: ["127.0.0.1"],
  // Archives accept files up to 20 MB (checked again by Django): let the Server Action carry them.
  experimental: { serverActions: { bodySizeLimit: "21mb" } },
  // The app shell worker is checked on every visit, so a new version reaches the installed app.
  async headers() {
    return [
      {
        source: "/sw.js",
        headers: [
          { key: "Cache-Control", value: "no-cache, no-store, must-revalidate" },
          { key: "Content-Type", value: "application/javascript; charset=utf-8" },
        ],
      },
    ];
  },
  // Routes are in English; old French addresses (links already sent, bookmarks) keep working.
  async redirects() {
    const moved: [string, string][] = [
      ["/espace-client/:entity/fichier/:rest*", "/customer-portal/:entity/file/:rest*"],
      ["/espace-client/:rest*", "/customer-portal/:rest*"],
      ["/portail/:entity/espace/:rest*", "/portal/:entity/space/:rest*"],
      ["/portail/:entity/fichier/:rest*", "/portal/:entity/file/:rest*"],
      ["/portail/:entity/unite/:rest*", "/portal/:entity/unit/:rest*"],
      ["/portail/:entity/visionneuse/:rest*", "/portal/:entity/viewer/:rest*"],
      ["/portail/:rest*", "/portal/:rest*"],
      ["/reserver/:entity/commande/:rest*", "/booking/:entity/order/:rest*"],
      ["/reserver/:rest*", "/booking/:rest*"],
      ["/signer/:token/fichier/:rest*", "/signer/:token/file/:rest*"],
      ["/archives/calendrier", "/archives/calendar"],
      ["/activites/:rest*", "/activities/:rest*"],
      ["/caisse/:rest*", "/cash-register/:rest*"],
      ["/carrieres/:rest*", "/careers/:rest*"],
      ["/chauffeur/:rest*", "/driver/:rest*"],
      ["/collecte/:rest*", "/collection/:rest*"],
      ["/moi", "/me"],
    ];
    return moved.map(([source, destination]) => ({ source, destination, permanent: true }));
  },
};

export default config;
