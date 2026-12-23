(() => {
    'use strict';
    const { defaults, saved, guest } = JSON.parse(document.getElementById('gv-theme').textContent);
    const storageKey = 'gamevault_colors';
    const fields = Object.keys(defaults);
    const valid = value => /^#[0-9a-f]{6}$/i.test(value);
    const palettes = {
        default: defaults,
        zerg: {accent: '#d947bd', background: '#09070d', panel: '#170f1c', border: '#432441', text: '#f1e8f2'},
        ocean: {accent: '#4ddbc3', background: '#07151c', panel: '#0f2430', border: '#254454', text: '#eefbff'},
        light: {accent: '#6941cd', background: '#f4f4fa', panel: '#ffffff', border: '#dadae9', text: '#1e1e32'},
    };
    let palette = { ...defaults, ...saved };
    if (guest) {
        try {
            if (saved) {
                localStorage.setItem(storageKey, JSON.stringify(saved));
            } else {
                const previous = JSON.parse(localStorage.getItem(storageKey));
                for (const key of fields) if (valid(previous?.[key])) palette[key] = previous[key];
            }
        } catch {
            // The session remains available when the browser blocks localStorage.
        }
    }

    function luminance(hex) {
        const rgb = hex.slice(1).match(/../g).map(pair => parseInt(pair, 16) / 255)
            .map(x => x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4);
        return rgb[0] * 0.2126 + rgb[1] * 0.7152 + rgb[2] * 0.0722;
    }
    function apply() {
        const style = document.documentElement.style;
        for (const key of fields) style.setProperty('--gv-custom-' + key, palette[key]);
        style.setProperty('--ink', luminance(palette.accent) > 0.18 ? '#0c0b16' : '#fff');
        style.colorScheme = luminance(palette.background) > 0.5 ? 'light' : 'dark';
        const warning = document.querySelector('#contrast');
        if (warning) {
            const text = luminance(palette.text) + 0.05;
            warning.hidden = ['background','panel'].every(key => {
                const bg = luminance(palette[key]) + 0.05;
                return Math.max(text, bg) / Math.min(text, bg) >= 4.5;
            });
        }
    }
    apply();
    document.addEventListener('DOMContentLoaded', () => {
        const form = document.querySelector('.appearance-editor');
        if (!form) return;
        function preview(syncInputs = false) {
            for (const key of fields) {
                if (syncInputs) form.elements[key].value = palette[key];
                document.getElementById('color-' + key).value = palette[key];
            }
            form.querySelectorAll('[data-theme]').forEach(button => {
                const preset = palettes[button.dataset.theme];
                button.setAttribute('aria-pressed', String(fields.every(key => preset[key] === palette[key])));
            });
            apply();
        }
        for (const key of fields) {
            const hex = form.elements[key];
            const picker = document.getElementById('color-' + key);
            picker.addEventListener('input', () => {
                palette[key] = hex.value = picker.value;
                preview();
            });
            hex.addEventListener('input', () => {
                if (valid(hex.value)) {
                    palette[key] = hex.value.toLowerCase();
                    preview();
                }
            });
        }
        form.querySelectorAll('[data-theme]').forEach(button => {
            button.addEventListener('click', () => {
                palette = { ...palettes[button.dataset.theme] };
                preview(true);
            });
        });
        preview(form.dataset.invalid !== 'yes');
    });
})();
