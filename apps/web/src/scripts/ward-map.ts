/** Lets a reader select a ward on the map, by mouse, touch or keyboard. Without it, a ward is a plain link. */
class WardMap extends HTMLElement {
  connectedCallback(): void {
    const select = this.querySelector<HTMLSelectElement>('#map-ward')!;
    this.querySelectorAll<HTMLElement>('[data-needs-script]').forEach((part) => {
      if (!part.classList.contains('picked')) part.hidden = false;
    });
    select.addEventListener('change', () => this.pick(select.value));
    this.querySelector('.wards')!.addEventListener('click', (event) => {
      const link = (event.target as Element).closest<SVGAElement>('a[data-code]');
      const plain = event instanceof MouseEvent && !event.ctrlKey && !event.metaKey && !event.shiftKey;
      if (!link || !plain) return;
      event.preventDefault();
      select.value = link.dataset.code!;
      this.pick(select.value);
    });
    if (this.dataset.selected) {
      select.value = this.dataset.selected;
      this.pick(select.value);
    }
  }

  private pick(code: string): void {
    const box = this.querySelector<HTMLElement>('.picked')!;
    const option = this.querySelector<HTMLOptionElement>(`option[value="${CSS.escape(code)}"]`);
    const link = this.querySelector<SVGAElement>(`a[data-code="${CSS.escape(code)}"]`);
    const shape = link?.querySelector('path')?.getAttribute('d') ?? '';
    this.querySelector('.chosen')!.setAttribute('d', shape);
    box.hidden = !link;
    if (!link || !option) {
      this.querySelector('.leader')!.setAttribute('d', '');
      return;
    }
    this.querySelector('.leader')!.setAttribute('d', `M${option.dataset.centre}L433 738`);
    box.querySelector('.name')!.textContent = option.textContent!.trim();
    box.querySelector('.value')!.textContent = option.dataset.value ?? '';
    box.querySelector('.says')!.textContent = option.dataset.says ?? '';
    box.querySelector('a')!.href = link.href.baseVal;
  }
}

customElements.define('ward-map', WardMap);
