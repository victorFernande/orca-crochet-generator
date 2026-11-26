"""Client localization without model reload or geometry side effects."""
I18N_JS = r"""
let language='pt',statusState={key:'status_ready',values:{},error:false};
function t(key,values={}){let text=translations[language]?.[key]||translations.en[key]||key;for(const [name,value]of Object.entries(values))text=text.replaceAll('{'+name+'}',String(value));return text;}
function showStatus(key,values={},error=false,raw=''){statusState={key,values,error,raw};const el=document.getElementById('status-message');el.textContent=key?t(key,values):raw;el.dataset.kind=error?'error':'';}
function setLanguage(code){language=translations[code]?code:'en';document.documentElement.lang=language;document.getElementById('language-select').value=language;
 for(const el of document.querySelectorAll('[data-i18n]'))el.textContent=t(el.dataset.i18n);
 for(const el of document.querySelectorAll('[data-i18n-aria]'))el.setAttribute('aria-label',t(el.dataset.i18nAria));
 refreshModelName();
 refreshObjectOptions();refreshSurfaceOptions();refreshActionButtons();showStatus(statusState.key,statusState.values,statusState.error,statusState.raw);
}
function initLanguages(){const select=document.getElementById('language-select');for(const item of languageMetadata){const option=document.createElement('option');option.value=item.code;option.textContent=item.native_name;select.appendChild(option);}
 select.addEventListener('change',e=>{setLanguage(e.target.value);sendToHost({type:'set_language',language});});setLanguage(language);
}
"""
