/** A link with `data-proof` opens in the panel. If anything goes wrong, the browser follows the link. */
const panel = document.querySelector<HTMLDialogElement>('.proof-panel');
const body = panel?.querySelector('div');

async function open(link: HTMLAnchorElement) {
  try {
    const answer = await fetch(link.href);
    const proof = answer.ok && new DOMParser().parseFromString(await answer.text(), 'text/html').querySelector('.proof');
    if (!proof) throw new Error('no proof');
    const top = document.createElement('h2');
    top.className = 'top';
    top.tabIndex = -1;
    top.textContent = proof.querySelector('h1')!.textContent;
    proof.querySelector('h1')!.replaceWith(top); // the page behind the panel already has a first heading
    body!.replaceChildren(document.adoptNode(proof));
    panel!.showModal();
    panel!.scrollTop = 0;
  } catch {
    location.href = link.href;
  }
}

document.addEventListener('click', (event) => {
  const link = (event.target as Element).closest<HTMLAnchorElement>('a[data-proof]');
  if (!panel || !link || event.button || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  void open(link);
});
panel?.querySelector('button')!.addEventListener('click', () => panel.close());
panel?.addEventListener('click', (event) => {
  if (event.target === panel) {
    const at = panel.getBoundingClientRect();
    if (event.clientX < at.left) panel.close(); // a click on the page behind
  }
});
