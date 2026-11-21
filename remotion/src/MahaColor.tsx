import React from 'react';
import {AbsoluteFill, interpolate, Easing, useCurrentFrame, useVideoConfig} from 'remotion';

// Original illustrated art direction (not the copyrighted YouTube reference).
// Teal / cobalt / copper-gold. Every movement is keyed to frame time,
// never CSS keyframes (which do not render deterministically in Remotion).
const CONTENT = {
  title: 'महामृत्युञ्जय मन्त्र',
  reference: 'ऋग्वेद ७.५९.१२',
  passages: [
    'ॐ त्र्यम्बकं यजामहे',
    'सुगन्धिं पुष्टिवर्धनम् ।',
    'उर्वारुकमिव बन्धनान्',
    'मृत्योर्मुक्षीय मामृतात् ॥',
    'भय र बन्धनबाट मुक्ति',
    'साहस र शान्तिको सन्देश',
    'ॐ शान्तिः'
  ],
} as const;
const golden = '#FFD797';
const particles = Array.from({length: 88}, (_, i) => ({
  left: ((i * 89 + 23) % 991) / 10,
  top: ((i * 47 + 137) % 967) / 10,
  size: 2 + (i % 5) * 1.2,
  speed: 12 + (i % 9) * 2,
  phase: i * 0.73
}));
const smooth = (t: number) => t * t * (3 - 2 * t);

const CenterIllustration: React.FC<{seconds: number}> = ({seconds}) => {
  const breath = 1 + Math.sin(seconds * 1.26) * .004;
  const glow = .67 + Math.sin(seconds * 1.8) * .09;
  return <div style={{position:'absolute',width:880,height:980,left:100,top:380,scale:breath}}>
    <div style={{position:'absolute',left:80,top:0,width:720,height:720,borderRadius:'50%',
      background:'radial-gradient(circle, #ffe8b5 0%, #e2a04d 28%, #2c92b1 56%, transparent 73%)',
      opacity:glow,filter:'blur(28px)'}}/>
    <svg viewBox="0 0 880 980" width="880" height="980" style={{position:'absolute',inset:0}}>
      <defs>
        <linearGradient id="skin" x1="0" x2="1" y1="0" y2="1">
          <stop offset="0%" stopColor="#7ddde3" /><stop offset="42%" stopColor="#268fa6"/>
          <stop offset="100%" stopColor="#105171"/>
        </linearGradient>
        <linearGradient id="saffron" x1="0" x2="1" y1="0" y2="1">
          <stop offset="0%" stopColor="#fff2bc" /><stop offset="55%" stopColor="#ffb55a"/>
          <stop offset="100%" stopColor="#af5626"/>
        </linearGradient>
      </defs>
      {/* Original simple colored Adiyogi silhouette: no borrowed character art */}
      <path d="M105 860 C150 625 285 590 360 600 L515 600 C620 595 748 680 795 860 L830 968 H35 Z"
        fill="url(#skin)" stroke="#163e68" strokeWidth="10"/>
      <path d="M286 680 C330 710 420 700 475 668 C555 713 613 714 654 680"
        fill="none" stroke="url(#saffron)" strokeWidth="23" strokeLinecap="round"/>
      <path d="M279 220 C225 285 238 518 274 628 Q350 675 441 650 Q570 655 618 594
        Q667 405 592 238 Q547 155 438 162 Q328 158 279 220 Z"
        fill="#123857" stroke="#0b2c4a" strokeWidth="18"/>
      <ellipse cx="444" cy="388" rx="161" ry="213" fill="url(#skin)" stroke="#26758d" strokeWidth="8"/>
      <path d="M345 359 Q396 326 431 350 M459 350 Q501 323 542 359"
        fill="none" stroke="#214c67" strokeWidth="12" strokeLinecap="round"/>
      <path d="M348 385 Q390 416 425 387 M465 387 Q501 417 536 385"
        fill="none" stroke="#153d59" strokeWidth="8" strokeLinecap="round"/>
      <path d="M400 472 Q444 500 494 471" fill="none" stroke="#bb6c54" strokeWidth="8"/>
      <ellipse cx="442" cy="339" rx="12" ry="18" fill="url(#saffron)"/>
      <path d="M330 273 Q442 247 558 273" fill="none" stroke="#fbe4aa" strokeWidth="10"/>
      <path d="M321 305 Q442 286 569 305" fill="none" stroke="#fbe4aa" strokeWidth="9"/>
      <path d="M357 159 C338 91 406 58 457 96 C493 25 601 104 556 171"
        fill="#173957" stroke="#f2be71" strokeWidth="7"/>
      <path d="M486 114 A70 70 0 1 0 548 69 A47 47 0 1 1 486 114"
        fill="#ffe0a0" stroke="#fdca7b" strokeWidth="3"/>
      <circle cx="443" cy="607" r="20" fill="#f1a24b"/>
      <circle cx="389" cy="619" r="15" fill="#e6a258"/>
      <circle cx="499" cy="619" r="15" fill="#e6a258"/>
    </svg>
  </div>
}

export const MahaColor: React.FC = () => {
  const frame=useCurrentFrame();const {fps,durationInFrames}=useVideoConfig();
  const seconds=frame/fps;
  const scene=Math.min(6,Math.floor(seconds/8.05));
  const local=(seconds-scene*8.05)/8.05;
  const pan=interpolate(local,[0,1],[-28,28],{extrapolateRight:'clamp',easing:Easing.bezier(.25,.1,.25,1)});
  const zoom=interpolate(local,[0,1],[1,1.12],{extrapolateRight:'clamp',easing:Easing.bezier(.25,.1,.25,1)});
  const enter=smooth(Math.min(1,Math.max(0,(frame-(scene*8.05*fps))/18)));
  const spin=seconds*6;
  const nextScene=Math.min(6,scene+1);
  const transition=Math.max(0,Math.min(1,(seconds-(scene+1)*8.05+1.5)/1.5));
  const fade=smooth(transition);
  return <AbsoluteFill style={{overflow:'hidden',color:'#fff2d1',
    background:'radial-gradient(ellipse at 50% 47%, #d8af70 0%, #347c9e 31%, #284181 62%, #0d2453 100%)'}}>
    <AbsoluteFill style={{background:'radial-gradient(ellipse at 26% 74%, #bb4e55a0, transparent 58%), radial-gradient(ellipse at 84% 19%, #49dfc470, transparent 53%)',
      opacity:.67+.1*Math.sin(seconds*.6),translate: `${pan*.6}px ${Math.sin(seconds*.4)*12}px`}}/>
    <AbsoluteFill style={{scale:zoom,translate:`${pan}px 0px`}}>
      <CenterIllustration seconds={seconds}/>
    </AbsoluteFill>
    <div style={{position:'absolute',left:190,top:420,width:700,height:700,border:'2px solid #f9ba79',
      borderRadius:'50%',boxShadow:'0 0 90px #ffc37577, inset 0 0 40px #ffcf9c45',
      opacity:.45,rotate:`${spin}deg`}}>
       {Array.from({length:18},(_,i)=><div key={i} style={{position:'absolute',width:7,height:7,backgroundColor:'#ffdd9d',borderRadius:'50%',top:'50%',left:'50%',translate:'-50% -50%',rotate:`${i*20}deg`,transformOrigin:'0 350px',scale:1.1}} />)}
    </div>
    {particles.map((p,i)=>{
      const y=(p.top*19.2-seconds*p.speed*2+1920)%1920;
      return <div key={i} style={{position:'absolute',left:p.left+'%',top:y,width:p.size,height:p.size,
        borderRadius:'50%',backgroundColor:'#ffd68c',boxShadow:'0 0 13px 4px #ffaf54aa',
        opacity:.25+.5*Math.abs(Math.sin(seconds*1.3+p.phase))}} />
    })}
    <AbsoluteFill style={{background:'linear-gradient(to top, #071631bb,transparent 43%)',pointerEvents:'none'}}/>
    <div style={{position:'absolute',top:250,left:120,right:120,textAlign:'center',
      fontFamily:'Noto Serif Devanagari,serif',fontWeight:700,fontSize:59,
      textShadow:'0 4px 18px #15213c,0 0 18px #d89c6f88',color:golden}}>
      {CONTENT.title}
    </div>
    <div style={{position:'absolute',top:340,left:120,right:120,textAlign:'center',
      fontFamily:'Noto Serif Devanagari,serif',fontSize:34,color:'#ffedd0'}}>
      {CONTENT.reference}
    </div>
    <div style={{position:'absolute',top:1250,left:135,right:135,textAlign:'center',
      fontFamily:'Noto Serif Devanagari,serif',fontWeight:700,
      fontSize:55,lineHeight:1.7,textShadow:'0 3px 13px #031b33',
      opacity:enter*(1-fade)}}>{CONTENT.passages[scene]}</div>
    {fade>0&&<div style={{position:'absolute',top:1250,left:135,right:135,
      textAlign:'center',fontFamily:'Noto Serif Devanagari,serif',
      fontWeight:700,fontSize:55,lineHeight:1.7,opacity:fade,
      textShadow:'0 3px 13px #031b33'}}>{CONTENT.passages[nextScene]}</div>}
    <div style={{position:'absolute',bottom:250,left:0,right:0,textAlign:'center',
      fontSize:24,fontFamily:'sans-serif',letterSpacing:4,color:'#efc68f'}}>
      MANTRAS - NEPALI WISDOM
    </div>
  </AbsoluteFill>;
};
