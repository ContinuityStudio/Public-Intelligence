/**
 * Suggestions while someone types: places and topics apart (PLT-35).
 *
 * The field is a combobox with a list, so arrow keys, Enter and Escape work and a screen reader follows.
 * Without this script, or when the API does not answer, the form still works.
 */
import { t } from '../strings/en';

interface Answer {
  places: { place: { name: string }; wards: string[]; path: string }[];
  topics: { topic: { label: string }; covered: boolean; path: string }[];
}

const WAIT = 120; // milliseconds after the last key
const WARDS = 3; // wards named beside a place

class SearchField extends HTMLElement {
  private input!: HTMLInputElement;
  private list!: HTMLElement;
  private status!: HTMLElement;
  private timer = 0;
  private request?: AbortController;
  private chosen = -1;

  connectedCallback(): void {
    this.input = this.querySelector('input')!;
    this.list = this.querySelector('[role=listbox]')!;
    this.status = this.querySelector('[role=status]')!;
    this.input.setAttribute('role', 'combobox');
    this.input.setAttribute('aria-autocomplete', 'list');
    this.input.setAttribute('aria-expanded', 'false');
    this.input.setAttribute('aria-controls', this.list.id);
    this.input.addEventListener('input', () => {
      window.clearTimeout(this.timer);
      this.timer = window.setTimeout(() => void this.ask(), WAIT);
    });
    this.input.addEventListener('keydown', (event) => this.key(event));
    this.addEventListener('focusout', (event) => {
      if (!this.contains(event.relatedTarget as Node | null)) this.close();
    });
  }

  private get options(): HTMLAnchorElement[] {
    return [...this.list.querySelectorAll<HTMLAnchorElement>('[role=option]')];
  }

  private async ask(): Promise<void> {
    this.request?.abort();
    const text = this.input.value.trim();
    if (!text) return this.close();
    this.request = new AbortController();
    try {
      const address = `${this.dataset.api}/suggestions?q=${encodeURIComponent(text.slice(0, 100))}&limit=5`;
      const response = await fetch(address, { signal: this.request.signal });
      if (response.ok) this.show((await response.json()) as Answer);
      else this.close();
    } catch {
      // A newer request replaced this one, or the network failed. The form works either way.
    }
  }

  private show(answer: Answer): void {
    const places = answer.places.map((p) => this.option(p.place.name, wards(p.wards), p.path));
    const topics = answer.topics.map((x) => this.option(x.topic.label, x.covered ? '' : t.search.notCovered, x.path));
    this.list.replaceChildren(...group(t.search.places, places), ...group(t.search.topics, topics));
    this.options.forEach((option, i) => (option.id = `${this.list.id}-${i}`));
    this.select(-1);
    const n = this.options.length;
    this.list.hidden = n === 0;
    this.input.setAttribute('aria-expanded', String(n > 0));
    this.status.textContent = n ? t.search.found(n) : t.search.nothing;
  }

  /** A link, so that a click or a tap works like any other link. */
  private option(name: string, note: string, path: string): HTMLAnchorElement {
    const link = document.createElement('a');
    link.className = 'option';
    link.role = 'option';
    link.href = path;
    link.tabIndex = -1;
    link.append(name);
    if (note) {
      const small = document.createElement('span');
      small.textContent = note;
      link.append(' ', small);
    }
    return link;
  }

  private key(event: KeyboardEvent): void {
    const count = this.options.length;
    if (event.key === 'Escape' && !this.list.hidden) {
      event.preventDefault();
      this.close();
    } else if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && !this.list.hidden) {
      event.preventDefault();
      // One step past either end is the field itself, with the typed words.
      const step = event.key === 'ArrowDown' ? 1 : -1;
      this.select(((this.chosen + 1 + step + count + 1) % (count + 1)) - 1);
    } else if (event.key === 'Enter' && this.chosen >= 0 && !this.list.hidden) {
      event.preventDefault();
      this.options[this.chosen]!.click();
    }
  }

  private select(index: number): void {
    this.chosen = index;
    this.options.forEach((option, i) => option.setAttribute('aria-selected', String(i === index)));
    const option = this.options[index];
    if (option) {
      this.input.setAttribute('aria-activedescendant', option.id);
      option.scrollIntoView({ block: 'nearest' });
    } else this.input.removeAttribute('aria-activedescendant');
  }

  private close(): void {
    this.request?.abort();
    this.select(-1);
    this.list.hidden = true;
    this.input.setAttribute('aria-expanded', 'false');
    this.status.textContent = '';
  }
}

function wards(names: string[]): string {
  if (names.length === 0) return '';
  const shown = names.slice(0, WARDS).join(', ');
  return t.search.inWards(names.length > WARDS ? `${shown} ${t.search.andMore(names.length - WARDS)}` : shown);
}

function group(name: string, options: HTMLElement[]): HTMLElement[] {
  if (options.length === 0) return [];
  const box = document.createElement('div');
  box.role = 'group';
  box.setAttribute('aria-label', name);
  const title = document.createElement('p');
  title.className = 'group';
  title.role = 'presentation';
  title.textContent = name;
  box.append(title, ...options);
  return [box];
}

customElements.define('search-field', SearchField);
