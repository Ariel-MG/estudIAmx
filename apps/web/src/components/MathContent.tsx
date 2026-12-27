import React, { useMemo } from 'react';
import katex from 'katex';

interface MathContentProps {
  text: string;
  className?: string;
}

interface Segment {
  type: 'text' | 'inline-math' | 'block-math';
  value: string;
}

function splitMathSegments(input: string): Segment[] {
  const segments: Segment[] = [];
  const pattern = /(\$\$[\s\S]+?\$\$|\$[^$\n]+?\$)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(input)) !== null) {
    if (match.index > lastIndex) {
      segments.push({ type: 'text', value: input.slice(lastIndex, match.index) });
    }
    const token = match[0];
    if (token.startsWith('$$') && token.endsWith('$$')) {
      segments.push({ type: 'block-math', value: token.slice(2, -2).trim() });
    } else {
      segments.push({ type: 'inline-math', value: token.slice(1, -1).trim() });
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < input.length) {
    segments.push({ type: 'text', value: input.slice(lastIndex) });
  }

  return segments;
}

export function MathContent({ text, className }: MathContentProps) {
  const segments = useMemo(() => splitMathSegments(text), [text]);

  return (
    <span className={className}>
      {segments.map((seg, idx) => {
        if (seg.type === 'text') {
          return <React.Fragment key={idx}>{seg.value}</React.Fragment>;
        }
        const displayMode = seg.type === 'block-math';
        const html = katex.renderToString(seg.value, {
          displayMode,
          throwOnError: false,
          strict: false,
          trust: false,
        });
        return displayMode ? (
          <span
            key={idx}
            className="math-block"
            dangerouslySetInnerHTML={{ __html: html }}
          />
        ) : (
          <span
            key={idx}
            className="math-inline"
            dangerouslySetInnerHTML={{ __html: html }}
          />
        );
      })}
    </span>
  );
}

const DISALLOWED_SVG_TAGS = new Set(['script', 'foreignobject', 'iframe', 'object', 'embed']);

export function sanitizeSvgMarkup(rawSvg: string): string | null {
  if (typeof DOMParser === 'undefined') {
    return null;
  }
  const parser = new DOMParser();
  const doc = parser.parseFromString(rawSvg, 'image/svg+xml');
  const root = doc.documentElement;
  if (!root || root.tagName.toLowerCase() !== 'svg' || doc.querySelector('parsererror')) {
    return null;
  }

  const walk = (el: Element) => {
    for (const child of Array.from(el.children)) {
      if (DISALLOWED_SVG_TAGS.has(child.tagName.toLowerCase())) {
        child.remove();
        continue;
      }
      walk(child);
    }
    for (const attr of Array.from(el.attributes)) {
      const name = attr.name.toLowerCase();
      const val = attr.value.trim().toLowerCase();
      if (name.startsWith('on')) {
        el.removeAttribute(attr.name);
      } else if (
        (name === 'href' || name === 'xlink:href') &&
        (val.startsWith('javascript:') || val.startsWith('data:text/html'))
      ) {
        el.removeAttribute(attr.name);
      }
    }
  };

  walk(root);
  return root.outerHTML;
}

interface SafeSvgStimulusProps {
  svgMarkup: string;
  label: string;
}

export function SafeSvgStimulus({ svgMarkup, label }: SafeSvgStimulusProps) {
  const sanitized = useMemo(() => sanitizeSvgMarkup(svgMarkup), [svgMarkup]);
  if (!sanitized) {
    return null;
  }
  return (
    <figure className="stimulus-box" aria-label={label}>
      <div className="stimulus-svg" dangerouslySetInnerHTML={{ __html: sanitized }} />
    </figure>
  );
}

interface SafeCuratedImageProps {
  src: string;
  alt: string;
}

export function SafeCuratedImage({ src, alt }: SafeCuratedImageProps) {
  const trimmed = src.trim();
  if (/^<svg\b/i.test(trimmed)) {
    return <SafeSvgStimulus svgMarkup={trimmed} label={alt} />;
  }

  const isSafe =
    trimmed.startsWith('/') ||
    trimmed.startsWith('https://') ||
    trimmed.startsWith('http://');

  if (!isSafe) {
    return null;
  }

  return (
    <figure className="stimulus-box">
      <img src={trimmed} alt={alt} className="stimulus-img" />
    </figure>
  );
}
