'use strict';
const one = selector => document.querySelector(selector);
const menu = one('.user-menu');
document.addEventListener('click', event => {
    if (menu && !menu.contains(event.target)) menu.open = false;
    const dismiss = event.target.closest('.message button');
    if (dismiss) dismiss.closest('.message').remove();
    const confirmation = event.target.closest('[data-confirm]');
    if (confirmation && !confirm(confirmation.dataset.confirm)) event.preventDefault();
});
document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && menu) menu.open = false;
    if (event.key === '/' && !event.ctrlKey && !event.metaKey && !event.altKey &&
        !event.target.matches('input,textarea,select,[contenteditable]')) {
        const input = one('#game-search') || one('.quick input');
        if (input?.offsetWidth) {
            event.preventDefault();
            input.focus();
        }
    }
});
window.addEventListener('pageshow', event => {
    if (event.persisted) location.reload();
});

const slides = [...document.querySelectorAll('.slide')];
const dots = [...document.querySelectorAll('.dots button')];
let index = 0;
function selectSlide(next) {
    index = (next + slides.length) % slides.length;
    slides.forEach((slide, i) => {
        slide.hidden = i !== index;
        dots[i].setAttribute('aria-pressed', String(i === index));
    });
}
dots.forEach((button, i) => button.addEventListener('click', () => selectSlide(i)));
document.querySelectorAll('[data-step]').forEach(button =>
    button.addEventListener('click', () => selectSlide(index + Number(button.dataset.step))));
if (dots.length) {
    let start;
    const hero = one('.spotlight');
    hero.addEventListener('touchstart', event => {start = event.touches[0];}, {passive: true});
    hero.addEventListener('touchend', event => {
        if (!start) return;
        const dx = event.changedTouches[0].clientX - start.clientX;
        const dy = event.changedTouches[0].clientY - start.clientY;
        if (Math.abs(dx) > 65 && Math.abs(dx) > Math.abs(dy)) selectSlide(index - Math.sign(dx));
    });
}

const library = one('.library-content');
if (library) {
    let controller;
    let saving = false;
    const notice = one('#library-notice');
    const headers = {'X-Requested-With': 'XMLHttpRequest'};

    async function refresh(url, push = true) {
        controller?.abort();
        controller = new AbortController();
        const response = await fetch(url, {headers, signal: controller.signal});
        if (response.redirected) return location.assign(response.url);
        if (!response.ok) throw new Error('library');
        const result = await response.json();
        library.innerHTML = result.html;
        if (push) history.pushState(null, '', url);
        if (push) library.scrollIntoView({block: 'start'});
    }
    function browse(url, push = true) {
        if (saving) return;
        refresh(url, push).catch(error => {
            if (error.name !== 'AbortError') location.assign(url);
        });
    }
    library.addEventListener('click', event => {
        const link = event.target.closest('.tabs a,.pages a');
        if (link && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
            event.preventDefault();
            browse(link.href);
        }
    });
    library.addEventListener('change', event => {
        if (event.target.matches('.status')) event.target.form.requestSubmit();
    });
    library.addEventListener('submit', async event => {
        event.preventDefault();
        const form = event.target;
        const data = new FormData(form);
        if (form.matches('.library-search')) {
            return browse(location.pathname + '?' + new URLSearchParams(data));
        }
        if (saving) return;
        controller?.abort();
        saving = true;
        library.inert = true;
        try {
            const response = await fetch(location.href, {method: 'POST', headers, body: data});
            if (response.redirected) return location.assign(response.url);
            if (!response.ok || !(await response.json()).success) throw new Error('save');
            await refresh(location.href, false);
            notice.textContent = 'Сохранено';
            setTimeout(() => {notice.textContent = '';}, 2000);
        } catch {
            alert('Не удалось обновить библиотеку. Проверь подключение и повтори попытку.');
            location.reload();
        } finally {
            saving = false;
            library.inert = false;
        }
    });
    window.addEventListener('popstate', () => browse(location.href, false));
}
document.addEventListener('error', event => {
    if (event.target.matches?.('.cover img')) event.target.hidden = true;
}, true);
document.querySelectorAll('.cover img').forEach(image => {
    if (image.complete && !image.naturalWidth) image.hidden = true;
});
