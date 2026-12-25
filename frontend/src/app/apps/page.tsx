import { permanentRedirect } from "next/navigation";

/** The modules hub was merged into the home page: /apps goes to /. */
export default function AppsHub() {
  permanentRedirect("/");
}
