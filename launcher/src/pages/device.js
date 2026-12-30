// WebView2 exposes the browser mapping, which may be virtualized by Steam Input.
import { esc } from '../util.js';

export function monitor(host) {
  let last = '';
  function poll() {
    if (!host.isConnected) return;
    const pads = [...(navigator.getGamepads?.() || [])].filter(Boolean);
    const html = pads.map(pad => {
      const id = pad.id;
      const ps = /054c|dualsense|dualshock|playstation/i.test(id);
      const sw = /057e|nintendo|switch|joy-con/i.test(id);
      const xbox = /045e|xbox|xinput/i.test(id);
      const family = /0df2|dualsense edge/i.test(id) ? 'DualSense Edge' :
        /0ce6|dualsense/i.test(id) ? 'DualSense' : /05c4|09cc|dualshock 4/i.test(id) ? 'DualShock 4' :
        ps ? 'PlayStation' : sw ? 'Nintendo' : xbox ? 'Xbox' : 'Gamepad';
      const labels = ps ? ['×','○','□','△'] : sw ? ['B','A','Y','X'] : xbox ? ['A','B','X','Y'] : ['0','1','2','3'];
      const stick = (i,x,y) => {
        const axis = n => Math.round(6*(pad.axes[n]||0));
        return `<circle cx="${x}" cy="${y}" r="14" fill="#071422"/><circle cx="${x+axis(i)}" cy="${y+axis(i+1)}" r="9" fill="#829aac"/>`;
      };
      return `<div class="field"><div><strong>${family}</strong><p class="dim">${esc(id)}</p></div>
        <svg viewBox="0 0 220 104" width="220" style="max-width:100%" aria-label="Physical input preview">
        <path fill="#30495e" d="M10 87 Q8 5 47 5 H173 Q212 5 210 87 Q205 108 181 92 L154 73 H66 L39 92 Q15 108 10 87"/>
        ${ps?'<rect x="80" y="11" width="60" height="31" rx="6" fill="#122437"/>':''}
        ${stick(0,ps?78:46,ps?60:35)}${stick(2,142,60)}
        <text x="${ps?45:79}" y="${ps?42:67}" text-anchor="middle" fill="white" font-size="29">+</text>
        ${labels.map((l,i)=>`<text x="${[175,193,157,175][i]}" y="${[61,43,43,25][i]}" text-anchor="middle" fill="${pad.buttons[i]?.pressed?'#ff7483':'#a0ffe5'}" font-weight="bold" font-size="17">${l}</text>`).join('')}
        </svg></div>`;
    }).join('') || '<p class="dim">Press a controller button to identify it.</p>';
    if (html !== last) host.innerHTML = last = html;
    setTimeout(poll,100);
  }
  poll();
}
