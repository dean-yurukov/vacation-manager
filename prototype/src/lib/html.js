import { h } from "preact";
import htm from "htm";

/** JSX-like templates without a build step: html`<p class=${name}>Hi</p>`. */
export const html = htm.bind(h);
