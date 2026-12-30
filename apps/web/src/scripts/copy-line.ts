/** Copies a line to quote together with its period, status and source. */
class CopyLine extends HTMLElement {
  connectedCallback() {
    if (!navigator.clipboard) return; // the text is on the page and can be selected
    this.hidden = false;
    this.querySelector('button')!.addEventListener('click', async () => {
      await navigator.clipboard.writeText(this.dataset.text!);
      this.querySelector('[role="status"]')!.textContent = this.dataset.done!;
    });
  }
}
customElements.define('copy-line', CopyLine);
