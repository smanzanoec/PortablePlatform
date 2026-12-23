import { useEffect, useMemo, useRef } from 'react';
import { ScrollArea } from '@mantine/core';
import { convertAnsiToHtml } from '../utils/ansi';

interface Props {
  text: string;
  autoScroll: boolean;
}

/** Terminal-style log view that renders ANSI colours and follows new output. */
const LogOutput = ({ text, autoScroll }: Props) => {
  const endRef = useRef<HTMLDivElement>(null);
  const html = useMemo(() => convertAnsiToHtml(text), [text]);

  useEffect(() => {
    if (autoScroll) endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [html, autoScroll]);

  return (
    <ScrollArea style={{ flex: 1 }}>
      <pre
        style={{ margin: 0, padding: 8, textAlign: 'left', whiteSpace: 'pre-wrap', fontFamily: 'Menlo, Consolas, monospace' }}
        dangerouslySetInnerHTML={{ __html: html }}
      />
      <div ref={endRef} />
    </ScrollArea>
  );
};

export default LogOutput;
