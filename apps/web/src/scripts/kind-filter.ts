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
    // A chart that shows two kinds together makes way for the chart of the chosen kind.
    for (const both of document.querySelectorAll<HTMLElement>('[data-kinds="all"]')) both.hidden = true;
    for (const one of document.querySelectorAll<HTMLElement>('[data-kinds]')) {
      if (one.dataset.kinds === kind) one.hidden = false;
    }
    for (const link of document.querySelectorAll<HTMLAnchorElement>('[data-keeps-filter]')) {
      link.search = `?kind=${encodeURIComponent(kind)}`;
    }
  }
}
customElements.define('kind-filter', KindFilter);
