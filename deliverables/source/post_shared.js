function logoHTML(size,id){
  const pin=size*1.25;
  return `<svg width="${pin*0.8}" height="${pin}" viewBox="0 0 80 100">
   <defs><linearGradient id="pg${id}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a6ff5c"/><stop offset="1" stop-color="#3fcf12"/></linearGradient>
   <filter id="gl${id}" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
   <path filter="url(#gl${id})" fill="url(#pg${id})" d="M40 2C19 2 4 17.5 4 37.5 4 63 40 98 40 98s36-35 36-60.5C76 17.5 61 2 40 2z"/>
   <g fill="#0b160a" transform="translate(40 38)"><path d="M-20 -9 Q-24 -9 -25 -4 L-28 10 Q-29 16 -24 16 Q-21 16 -18 11 L-15 7 H15 L18 11 Q21 16 24 16 Q29 16 28 10 L25 -4 Q24 -9 20 -9 Z"/></g>
   <g fill="#a6ff5c" transform="translate(40 38)"><rect x="-17" y="-2.2" width="10" height="4.4" rx="1"/><rect x="-14.2" y="-5" width="4.4" height="10" rx="1"/><circle cx="11" cy="-3" r="2.6"/><circle cx="16" cy="2" r="2.6"/></g></svg>
   <span class="word" style="font-size:${size}px">RENT<b>2</b>PLAY</span>`;
}
const WA=`<svg viewBox="0 0 32 32"><path fill="#7dff2f" d="M16 3C9 3 3.3 8.6 3.3 15.6c0 2.4.7 4.7 1.9 6.7L3 29l6.9-2.1c1.9 1 4 1.6 6.1 1.6 7 0 12.7-5.7 12.7-12.7S23 3 16 3zm0 23.1c-2 0-3.9-.6-5.5-1.6l-.4-.2-4.1 1.2 1.3-4-.3-.4c-1.1-1.700-1.7-3.6-1.7-5.6C5.3 9.8 10.1 5 16 5s10.7 4.8 10.7 10.600S21.9 26.1 16 26.1zm5.9-8c-.3-.2-1.9-.9-2.2-1-.3-.1-.5-.2-.7.2-.2.3-.8 1-1 1.2-.2.2-.4.2-.7.1-.3-.2-1.4-.5-2.6-1.6-1-.9-1.6-1.9-1.8-2.2-.2-.3 0-.5.1-.7l.5-.6c.2-.2.2-.3.3-.6.1-.2 0-.4 0-.6-.1-.2-.7-1.7-1-2.3-.3-.6-.5-.5-.7-.5h-.6c-.2 0-.6.1-.9.4-.3.3-1.2 1.1-1.2 2.8 0 1.6 1.2 3.200 1.3 3.4.2.2 2.3 3.5 5.6 4.9 2.8 1.1 3.3.9 3.9.8.6-.1 1.9-.8 2.2-1.5.3-.8.3-1.4.2-1.5-.1-.3-.3-.4-.6-.5z"/></svg>`;
const ICON={
 cal:`<svg viewBox="0 0 24 24" fill="none" stroke="#7dff2f" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4.5" width="18" height="16" rx="3"/><path d="M3 9.5h18M8 2.8v3.4M16 2.8v3.4"/><g fill="#7dff2f" stroke="none"><circle cx="8" cy="13.3" r="1.2"/><circle cx="12" cy="13.3" r="1.2"/><circle cx="16" cy="13.3" r="1.2"/><circle cx="8" cy="17" r="1.2"/><circle cx="12" cy="17" r="1.2"/></g></svg>`,
 truck:`<svg viewBox="0 0 24 24" fill="none" stroke="#7dff2f" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 6.5h11v9.5h-11zM13.5 9.5h4l3.5 3.5v3h-7.5"/><circle cx="6.5" cy="17.5" r="2"/><circle cx="17" cy="17.5" r="2"/></svg>`,
 shield:`<svg viewBox="0 0 24 24" fill="none" stroke="#7dff2f" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2.8l8 3v6c0 4.8-3.4 8.3-8 9.6-4.6-1.3-8-4.8-8-9.6v-6z"/><path d="M8.3 12.2l2.6 2.6 4.9-5"/></svg>`,
 tagi:`<svg viewBox="0 0 24 24" fill="none" stroke="#061006" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12.6V4.5A1.5 1.5 0 0 1 4.5 3h8.1l8.4 8.4-9.6 9.6z"/><circle cx="8" cy="8" r="1.6" fill="#061006"/></svg>`
};
function streaks(list){return list.map(s=>`<div class="streak${s.t?' thin':''}" style="width:${s.l}px;transform:translate(${s.x}px,${s.y}px) rotate(-24deg)"></div>`).join('')}
