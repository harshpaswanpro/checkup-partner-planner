import { play } from './case.js'
import { scanner } from './scene.js'
import D from './data.json'
const share = p => { const m = p.reduce((a, i) => a | 1 << i, 0); return 100 * D.work.filter(w => w[2] & m).length / D.work.length }, BEST = [0, 2, 4], best = share(BEST), nm = s => s.replace('Mallya Audikesh Diagnostics Center', 'Mallya Audikesh Center')
play({
  repo: 'checkup-partner-planner', world: scanner, look: { exposure: 1.05, bloom: .32, threshold: 1.1, vignette: .6 }, env: .5, bakeAt: [0, 2, 1.5], first: { pick: BEST, now: true }, replay: 'Sign three labs',
  views: { intro: t => t ? [[1.9, 3.7, 6.6], [0, .3, 0], 52] : [[2.0, 3.0, 4.9], [-1.45, 1.15, 0], 48], play: t => t ? [[0, 5.6, 4.6], [0, -.05, .7], 52] : [[0, 4.6, 3.7], [0, .6, .55], 50], story: t => t ? [[-1.6, 3.9, 6.4], [0, .2, 0], 52] : [[-1.7, 3.1, 4.8], [1.5, 1.0, 0], 48] },
  game(api) {
    let p = []; api.set({ pick: [], now: true })
    const draw = (end = false) => { const s = share(p), e = api.html(`<div class="meter"><span>Workplaces with a lab nearby</span><b>${s.toFixed(0)}%</b><i><u style="width:${s}%"></u></i></div>` + D.deals.map((d, i) => `<button class="lab ${p.includes(i) ? 'on' : ''}" data-i="${i}" ${p.length === 3 && !p.includes(i) ? 'disabled' : ''}><b>${nm(d[0])}</b><small>${d[1]} ${d[1] > 1 ? 'branches' : 'branch'}</small></button>`).join('')); if (end) e.querySelectorAll('.lab').forEach(b => b.disabled = true); else e.querySelectorAll('.lab').forEach(b => b.onclick = () => { const i = +b.dataset.i; p = p.includes(i) ? p.filter(x => x !== i) : [...p, i]; api.set({ pick: p }); api.snd.tone([500 + 60 * p.length]); draw() }) }
    const check = () => { const s = share(p), ok = s >= best - .05; draw(true); api.snd[ok ? 'good' : 'bad'](); api.say(ok ? 'The best three' : `${s.toFixed(0)}% for you, ${best.toFixed(0)}% is possible`, ok ? 'You covered 62% of workplaces with three signatures.' : 'The best three are Neuberg Anand, Medall Clumax and Lupin. Lupin has only four branches, but they stand where the others do not.'); api.acts([['See the answer', api.story, 'go'], ['Try again', api.again]]) }
    draw(); api.say('Which three do you sign?', 'You sell health check-ups to companies in Bengaluru. Staff only go if a lab is within 2 km of the office. Tap a lab and watch the city light up.'); api.acts([['I am done', () => p.length === 3 ? check() : api.say('Three, please', `You have signed ${p.length}. Sign three labs to finish.`), 'go']], false)
  },
  steps: [
    ['3 contracts', 'reach 62% of workplaces', 'Neuberg Anand, Medall Clumax and Lupin Diagnostics. Each green light is a real workplace with one of their labs within 2 km.', { pick: [0, 2, 4], now: true }],
    ['8 contracts', 'reach only 60% if you sign single labs', 'Even the eight best single labs do less than three chains. For a small team, fewer signatures also means faster.', { pick: [7], now: true }],
    ['75% or 84%', 'biggest chains, or the right mix', 'Signing the eight chains with the most branches gives 75%. Swapping some of them for small labs in empty areas gives 84%.', { pick: [0, 1, 2, 4, 5, 7] }],
    ['3 times', 'the price for the same check-up', 'One named package costs ₹687 at the cheapest lab and ₹2,049 at the dearest. If an employer pays ₹999, only two labs work at list price.', { pick: [0, 1, 2, 4, 5, 7], now: true }],
    ['180 labs', 'from the real map of Bengaluru', 'The map misses some places, so I removed 30% at random, 200 times. Neuberg and Medall came back in 98% of the plans. <a href="tool/">Open the full planner</a> to sign all eight.', { pick: [0, 2], now: true }]]
})
