// Twitch stream on the home page. The channel name is data-channel on #stream; with none, the section stays hidden.
// Nothing is loaded from Twitch until the section is nearly on screen. Twitch's own player says when the channel is live.
{
const sec=document.getElementById('stream'),box=sec.querySelector('.stream'),screen=box.querySelector('.screen');
const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
const channel=sec.dataset.channel.trim().toLowerCase();
const TEXT={
 idle:['On Twitch','Ryan makes the game and plays the newest version on stream. There are no set days, so follow the channel and Twitch will tell you when the next one starts.','Follow on Twitch'],
 offline:['Offline Right Now','Ryan makes the game and plays the newest version on stream. There are no set days, so follow the channel and Twitch will tell you when the next one starts.','Follow on Twitch'],
 live:['Live on Twitch','Ryan is streaming right now. The video starts muted, so turn the sound on in the player. Chat is on Twitch.','Open Chat on Twitch']};
function show(state){box.dataset.state=state;const [chip,text,btn]=TEXT[state];
 box.querySelector('.state span').textContent=chip;box.querySelector('.lead').textContent=text;box.querySelector('.btn span').textContent=btn}
function load(){const s=document.createElement('script');s.src='https://player.twitch.tv/js/embed/v1.js';
 s.onload=()=>{const P=window.Twitch.Player,div=document.createElement('div');div.id='twitch-player';screen.prepend(div);
  const p=new P('twitch-player',{channel,width:'100%',height:'100%',muted:true,autoplay:!still});
  const live=()=>{clearTimeout(wait);if(box.dataset.state==='live')return;show('live');if(!still)p.play()};
  // A channel that is already live sends READY and nothing else; an offline one sends OFFLINE together with READY.
  let wait;p.addEventListener(P.READY,()=>{if(box.dataset.state==='idle')wait=setTimeout(live,500)});
  p.addEventListener(P.ONLINE,live);p.addEventListener(P.PLAYING,live);
  p.addEventListener(P.OFFLINE,()=>{clearTimeout(wait);show('offline')})};
 document.head.append(s)} // if Twitch is blocked or down, the card simply stays as it is
if(/^[a-z0-9_]{2,25}$/.test(channel)){
 box.querySelector('.btn').href='https://www.twitch.tv/'+channel;show('idle');sec.hidden=false;
 const io=new IntersectionObserver(e=>{if(!e.some(x=>x.isIntersecting))return;io.disconnect();
  if(screen.clientWidth>=400&&screen.clientHeight>=300)load()},{rootMargin:'300px'});io.observe(sec)}
}
