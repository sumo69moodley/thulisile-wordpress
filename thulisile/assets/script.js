(function () {
  const toggle = document.querySelector('.nav-toggle');
  const nav = document.querySelector('.nav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      nav.classList.toggle('nav-open');
      toggle.setAttribute('aria-expanded', nav.classList.contains('nav-open') ? 'true' : 'false');
    });
    nav.querySelectorAll('a').forEach(a => {
      a.addEventListener('click', () => nav.classList.remove('nav-open'));
    });
  }

  const rotator = document.getElementById('rotator');
  if (rotator) {
    const items = rotator.querySelectorAll('.rotator-item');
    let i = 0;
    setInterval(() => {
      items[i].classList.remove('active');
      i = (i + 1) % items.length;
      items[i].classList.add('active');
    }, 4200);
  }

  document.querySelectorAll('form[data-form]').forEach(form => {
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      const btn = form.querySelector('button[type="submit"]');
      const label = btn ? btn.textContent : '';
      if (btn) { btn.disabled = true; btn.textContent = 'Sending...'; }

      const oldError = form.querySelector('.form-error');
      if (oldError) oldError.remove();

      fetch('/contact.php', {
        method: 'POST',
        body: new FormData(form),
        headers: { 'Accept': 'application/json' }
      })
        .then(res => res.json().catch(() => ({})).then(data => {
          if (!res.ok || !data.ok) throw new Error(data.error || 'Sorry, your message could not be sent. Please email thuli@thulisile.africa directly.');
        }))
        .then(() => {
          form.innerHTML = '<div style="text-align:center;padding:32px;"><h3 style="color:var(--brown-deep);margin-bottom:8px;">Thank you.</h3><p style="color:var(--brown-rich);">We\'ll be in touch shortly.</p></div>';
        })
        .catch(err => {
          if (btn) { btn.disabled = false; btn.textContent = label; }
          const p = document.createElement('p');
          p.className = 'form-error';
          p.style.cssText = 'color:#a33;margin-top:12px;';
          p.textContent = err.message || 'Sorry, your message could not be sent. Please email thuli@thulisile.africa directly.';
          form.appendChild(p);
        });
    });
  });
})();
