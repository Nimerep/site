(() => {
  const prompt = document.querySelector('#ai-profile-prompt');
  if (!prompt) return;

  document.querySelector('[data-ai-gemini]').addEventListener('click', () => {
    prompt.open = true;
  });

  if (!navigator.clipboard) return;
  const copy = prompt.querySelector('[data-ai-copy]');
  const text = prompt.querySelector('[data-ai-prompt]');
  const status = prompt.querySelector('[data-ai-status]');
  copy.hidden = false;
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(text.textContent.trim());
      status.textContent = 'Upit je kopiran.';
    } catch {
      status.textContent = 'Označi tekst upita i kopiraj ga ručno.';
    }
  });
})();
