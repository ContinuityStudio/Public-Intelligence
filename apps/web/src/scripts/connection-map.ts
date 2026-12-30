/** Shows one link beside the diagram. The panel holds a copy of the list item, so both say the same. */
class ConnectionMap extends HTMLElement {
  connectedCallback() {
    const select = this.querySelector('select');
    const list = this.querySelector<HTMLDetailsElement>('.list');
    if (!select || !list) return;
    for (const el of this.querySelectorAll<HTMLElement>('[data-needs-script]')) el.hidden = false;
    this.dataset.ready = '';
    list.open = false;
    select.addEventListener('change', () => this.show(select.value, true));
    this.querySelector('svg')?.addEventListener('click', (event) => {
      const line = (event.target as Element).closest<SVGGElement>('[data-line]');
      if (line) this.show(line.dataset.line!, true);
    });
    addEventListener('hashchange', () => this.fromAddress());
    this.fromAddress();
  }

  fromAddress() {
    const asked = /^#link-(\d+)$/.exec(location.hash)?.[1];
    this.show(asked && this.item(asked) ? asked : '1', false);
  }

  item(number: string) {
    return this.querySelector(`#link-${number} article`);
  }

  show(number: string, keep: boolean) {
    const item = this.item(number);
    if (!item) return;
    this.querySelector('select')!.value = number;
    this.querySelector('.shown')!.replaceChildren(item.cloneNode(true));
    for (const line of this.querySelectorAll('[data-line]')) line.classList.toggle('chosen', line.getAttribute('data-line') === number);
    const chosen = this.querySelector('.chosen');
    chosen?.parentNode?.append(chosen); // drawn last, so that no other line covers it
    if (keep) history.replaceState(null, '', `#link-${number}`);
  }
}
customElements.define('connection-map', ConnectionMap);
