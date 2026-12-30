/** Shows only the chosen wards and one kind of report. The choice is in the address: ?wards=12,87&kind=... */
class WardCompare extends HTMLElement {
  private wards: number[] = [];

  connectedCallback() {
    const asked = new URLSearchParams(location.search);
    const known = new Set([...this.querySelectorAll<HTMLOptionElement>('#add option')].map((o) => Number(o.value)));
    this.wards = [...new Set((asked.get('wards') ?? '').split(',').map(Number))].filter((n) => known.has(n)).slice(0, this.most);
    const radio = this.radios().find((r) => r.value === asked.get('kind'));
    if (radio) radio.checked = true;
    this.querySelector<HTMLElement>('.controls')!.hidden = false;
    for (const r of this.radios()) r.addEventListener('change', () => this.show(true));
    this.querySelector('form')!.addEventListener('submit', (event) => {
      event.preventDefault();
      this.wards = [...new Set([...this.wards, Number(this.querySelector('select')!.value)])].slice(0, this.most);
      this.show(true);
    });
    this.querySelector('.chosen')!.addEventListener('click', (event) => {
      const button = (event.target as Element).closest('button');
      if (!button) return;
      this.wards = this.wards.filter((n) => n !== Number(button.value));
      this.show(true);
      (this.querySelector<HTMLElement>('.chosen button') ?? this.querySelector('select')!).focus();
    });
    this.show(false);
  }

  private get most() {
    return Number(this.dataset.most);
  }
  private radios = () => [...this.querySelectorAll<HTMLInputElement>('input[name="kind"]')];

  private show(keep: boolean) {
    this.wards.sort((a, b) => a - b); // always by number, never by figure
    const kind = this.radios().find((r) => r.checked)!.value;
    for (const table of this.querySelectorAll<HTMLElement>('[data-table]')) table.hidden = table.dataset.table !== kind;
    for (const row of this.querySelectorAll<HTMLElement>('[data-ward]')) {
      row.hidden = this.wards.length > 0 && !this.wards.includes(Number(row.dataset.ward));
    }
    this.querySelector('.chosen')!.replaceChildren(
      ...this.wards.map((n) => {
        const button = document.createElement('button');
        const name = this.querySelector(`#add option[value="${n}"]`)!.textContent!;
        button.type = 'button';
        button.value = String(n);
        button.textContent = `${name} ×`;
        button.setAttribute('aria-label', `${this.dataset.remove} ${name}`);
        const item = document.createElement('li');
        item.append(button);
        return item;
      }),
    );
    this.querySelector<HTMLButtonElement>('form button')!.disabled = this.wards.length >= this.most;
    if (keep) history.replaceState(null, '', `?${this.wards.length ? `wards=${this.wards.join(',')}&` : ''}kind=${kind}`);
  }
}
customElements.define('ward-compare', WardCompare);
