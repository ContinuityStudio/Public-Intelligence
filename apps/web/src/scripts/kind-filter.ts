/**
 * Shows one kind of report. The choice is in the address (`?kind=network_leak`), so a link opens the same
 * view. Parts of the page that belong to one kind carry `data-kind`. Caveats and sources never do.
 */
class KindFilter extends HTMLElement {
  connectedCallback() {
    this.hidden = false;
    const kind = new URLSearchParams(location.search).get('kind');
    const chip = [...this.querySelectorAll<HTMLElement>('[data-chosen]')].find((el) => el.dataset.chosen === kind);
    if (!kind || !chip) return;
    chip.hidden = false;
    this.querySelector('details')!.hidden = true;
    for (const part of document.querySelectorAll<HTMLElement | SVGElement>('[data-kind]')) {
      if (part.dataset.kind !== kind) part.setAttribute('hidden', '');
    }
    // Charts with a version for each kind. The one that shows two kinds together has no kind of its own.
    for (const one of document.querySelectorAll<HTMLElement>('[data-kinds]')) one.hidden = one.dataset.kinds !== kind;
    for (const link of document.querySelectorAll<HTMLAnchorElement>('[data-keeps-filter]')) {
      link.search = `?kind=${encodeURIComponent(kind)}`;
    }
  }
}
customElements.define('kind-filter', KindFilter);
