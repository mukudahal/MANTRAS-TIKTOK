import React from 'react';
import {Composition} from 'remotion';
import {MahaColor} from './MahaColor';
export const RemotionRoot: React.FC = () => <Composition id="MahaColor" component={MahaColor}
  durationInFrames={1690} fps={30} width={1080} height={1920} />;
