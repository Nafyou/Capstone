// A job and its evidence come from trusted application storage, never the model.
import {createHash} from 'node:crypto'
export type Source = Readonly<{id:string; version:number; pages:readonly string[]}>
type Job = Readonly<{year:number; page:number; digest:string}>
type Decision = {status:'hold'} | {status:'review'; year:number; page:number;
    digest:string; line:number; qre_cents:number; quote:string}

export function pin(source:Source, page:number, year:number):Job {
  if (!Number.isSafeInteger(page) || page < 1 || page > source.pages.length ||
      !Number.isSafeInteger(year) || year < 2022 || year > 2025)
    throw new RangeError('Unsupported practice page or tax year')
  const digest = createHash('sha256').update(JSON.stringify(
    [source.id,source.version,page,year,source.pages[page-1]]
  )).digest('hex')
  return Object.freeze({year,page,digest})
}

// proposed must be parsed JSON. Never merge it into a record or execute its content.
export function assess(current:Source, job:Job, proposed:unknown):Decision {
  const hold = {status:'hold'} as const
  if (!proposed || typeof proposed !== 'object' || Array.isArray(proposed)) return hold
  const p = proposed as Record<string,unknown>
  if (Object.keys(p).sort().join('|') !== 'digest|line|page|qre_cents|quote|year' ||
      Object.keys(p).length !== 6) return hold
  const {year,page,digest} = job
  if (page > current.pages.length || pin(current,page,year).digest !== digest ||
      p.digest !== digest || p.page !== page || p.year !== year) return hold
  const text = current.pages[page-1]
  if (text.length > 8192 || /[^ -~\n]/.test(text)) return hold
  const rows = text.split('\n')
  const line = year < 2024 ? 28 : 20
  const rev = year === 2022 ? 2020 : Math.min(2024,year)
  if (rows.length !== 5 || rows[0] !== 'Form 6765 SYNTHETIC EXTRACT' ||
      rows[1] !== `Section B Rev. ${rev} Tax year ${year}` ||
      !rows[2].startsWith(`${line-1} Previous line `) ||
      !rows[4].startsWith(`${line+1} Prior three years `) ||
      !rows[3].startsWith(`${line} Total qualified research expenses `) ||
      rows[3] !== p.quote || p.line !== line) return hold

  const usd = /^\$(0|[1-9][0-9]{0,2}(?:,[0-9]{3}){0,3})\.([0-9]{2})$/
  const amounts = rows.slice(2).map(r=>usd.exec(r.slice(r.indexOf('$'))))
  // Only allow one token after each label; reject extra instructions or hidden rows.
  const labels = [`${line-1} Previous line`,`${line} Total qualified research expenses`,`${line+1} Prior three years`]
  if (!amounts.every((m,i)=>m && rows[i+2] === labels[i]+' '+m[0])) return hold
  const [,whole,fraction] = amounts[1]!
  const cents = Number(whole.replaceAll(',',''))*100 + Number(fraction)
  if (p.qre_cents !== cents) return hold
  return {status:'review',year,page,digest,line,qre_cents:cents,quote:rows[3]}
}
