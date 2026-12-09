"use client";

export default function LinkFilter({ options, value, from }: { options: [string, string][]; value: string; from?: string }) {
  return (
    <form className="filters">
      {from && <input type="hidden" name="from" value={from} />}
      <label>Relation type
        <select name="link" defaultValue={value} onChange={(e) => e.currentTarget.form?.submit()}>
          <option value="">All relations</option>
          {options.map(([v, label]) => <option key={v} value={v}>{label}</option>)}
        </select>
      </label>
      <noscript><button>Apply</button></noscript>
    </form>
  );
}
