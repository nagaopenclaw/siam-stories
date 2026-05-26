# ffmpeg Filter-Complex Comma Escaping

## The Problem

ffmpeg's filter graph parser uses the comma (`,`) as a **separator between filters**. When a filter function argument contains a comma — e.g. `max(1080,iw)`, `if(eq(on,1),1.0,1.12)` — the parser splits on those commas, producing malformed filter expressions and exit code 234.

## Symptom

```
[AVFilterGraph @ ...] Error parsing filterchain '...scale=max(1080,iw)...' around: ,crop=1080...
Failed to set value '...' for option 'filter_complex': Invalid argument
Error parsing global options: Invalid argument
```

## The Fix

Wrap any filter parameter that contains a comma in **single quotes** (`'...'`). Single quotes group the entire expression as a single argument, hiding internal commas from the parser.

## Affected Filters

| Filter | Wrong | Correct |
|--------|-------|---------|
| scale | `scale=max(1080,iw):max(1920,ih)` | `scale='max(1080,iw)':'max(1920,ih)'` |
| zoompan | `zoompan=z=if(eq(on,1),1.0,min(...))` | `zoompan=z='if(eq(on,1),1.0,min(...))'` |
| geq | `geq=a=if(gt(...),0,255)` | `geq=a='if(gt(...),0,255)'` |
| geq (pixel) | `geq=lum=p(X,Y)` | `geq=lum='p(X,Y)'` |

## Rule of Thumb

If a filter option value contains ANY of `(`, `)`, `,` wrap the entire `key=value` pair's value in single quotes:

```python
# Python f-string building the filter:
f"scale='max(1080,iw)':'max(1920,ih)':..."
f"zoompan=z='if(eq(on,1),1.0,min(zoom+0.0005,1.12))':d={nf}:..."
f"geq=lum='p(X,Y)':a='if(gt(sqrt(pow(X-162,2)+pow(Y-162,2)),162),0,255)'"
```

## How to Build Filter Strings in Python

Use f-strings with single quotes inside — Python's single-quote delimited strings can contain the `'` character by escaping or using different outer quotes:

```python
# CORRECT: double-quoted f-string with single-quoted filter values
flt = f"[{i}:v]scale='max(1080,iw)':'max(1920,ih)':zoompan=z='if(eq(on,1),1.0,min(zoom+0.0005,1.12))':d={nf}:s=1080x1920,fps=25[v{i}];"

# CORRECT: single-quoted string, double-quoted filter values
flt = f'[{i}:v]scale="max(1080,iw)":"max(1920,ih)":zoompan=z="if(eq(on,1),1.0,min(zoom+0.0005,1.12))":d={nf}:s=1080x1920,fps=25[v{i}];'
```

Note: Single quotes are the ffmpeg-standard grouping delimiter. Double quotes also work in recent ffmpeg versions, but single quotes are the canonical choice.
