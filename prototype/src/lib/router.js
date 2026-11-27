import { useEffect, useState } from "preact/hooks";

export const ROUTES = ["overview", "calendar", "requests", "approvals"];

function currentRoute() {
  const name = location.hash.replace(/^#\/?/, "").split(/[/?]/)[0];
  return ROUTES.includes(name) ? name : "overview";
}

/** Hash routing ("#/calendar") keeps the prototype a plain static site. */
export function useRoute() {
  const [route, setRoute] = useState(currentRoute);
  useEffect(() => {
    const onChange = () => setRoute(currentRoute());
    addEventListener("hashchange", onChange);
    return () => removeEventListener("hashchange", onChange);
  }, []);
  return route;
}

export const href = (route) => (route === "overview" ? "#/" : `#/${route}`);

export function navigate(route) {
  location.hash = href(route);
}
