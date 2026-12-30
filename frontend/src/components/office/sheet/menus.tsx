"use client";

import {
  ArrowDownAZ,
  ArrowUpAZ,
  Calendar,
  ChartColumn,
  CheckSquare,
  ChevronDownSquare,
  CopyMinus,
  Eye,
  Filter as FilterIcon,
  FunctionSquare,
  Hash,
  Grid3x3,
  Keyboard,
  Link2,
  ListFilter,
  Lock,
  Maximize,
  MessageSquareText,
  Paintbrush2,
  Palette,
  RefreshCw,
  Rows3,
  Scissors,
  Sigma,
  SortAsc,
  Table2,
  Tag,
  WandSparkles,
} from "lucide-react";

import { Colors, Menu, MenuItem } from "../toolbar";
import { rangeName, type Range } from "./address";
import type { SheetAsk } from "./dialogs";
import type { FilterView, Sheet, Workbook } from "./model";
import type { MoreWords } from "./more-words";
import { zoneOf } from "./rules";
import type { Words } from "./words";

const rule = <span className="my-1 border-t border-line" aria-hidden />;
const newId = () => Math.random().toString(36).slice(2, 9);

/** Menus above the buttons of the spreadsheet: what has no button of its own. */
export function SheetMenus({
  book,
  sheet,
  range,
  table,
  canEdit,
  x,
  w,
  view,
  setView,
  onAsk,
  onChart,
  onSort,
  onFilter,
  onPaste,
  onStamp,
  onCheck,
  onTrim,
  onRefresh,
  onFit,
  onShowSheet,
}: {
  book: Workbook;
  sheet: Sheet;
  range: Range;
  table: Range;
  canEdit: boolean;
  x: MoreWords;
  w: Words;
  view: { zoom: number; formulas: boolean };
  setView: (v: { zoom?: number; formulas?: boolean }) => void;
  onAsk: (a: SheetAsk) => void;
  onChart: () => void;
  onSort: (down: boolean) => void;
  onFilter: () => void;
  onPaste: (what: "values" | "format" | "transposed") => void;
  onStamp: (what: "today" | "now") => void;
  onCheck: () => void;
  onTrim: () => void;
  onRefresh: () => void;
  onFit: () => void;
  onShowSheet: (s: Sheet) => void;
}) {
  const hidden = book.all().filter((s) => s.hidden);
  const band = sheet.rules.bands.find((b) => {
    const z = zoneOf(b);
    return z && z.r1 <= range.r1 && z.r2 >= range.r1 && z.c1 <= range.c1 && z.c2 >= range.c1;
  });
  const freeze = (rows: number, cols: number) => book.set(sheet, "freeze", { rows, cols });
  const applyView = (v: FilterView) => book.setLocal(sheet, v.filter);
  return (
    <div className="flex shrink-0 items-center gap-0.5 overflow-x-auto bg-surface px-2 pt-1" role="menubar">
      {canEdit && (
        <>
          <Menu label={x.insert} text={x.insert}>
            {(close) => {
              const then = (fn: () => void) => () => (close(), fn());
              return (
                <>
                  <MenuItem icon={ChartColumn} onClick={then(onChart)}>
                    {x.image}
                  </MenuItem>
                  <MenuItem icon={Table2} onClick={then(() => onAsk("pivot"))}>
                    {sheet.pivot ? x.pivotEdit : x.pivot}
                  </MenuItem>
                  <MenuItem icon={Sigma} onClick={then(() => onAsk("functions"))}>
                    {x.allFunctions}…
                  </MenuItem>
                  {rule}
                  <MenuItem icon={CheckSquare} onClick={then(onCheck)}>
                    {x.checkbox}
                  </MenuItem>
                  <MenuItem icon={ChevronDownSquare} onClick={then(() => onAsk("dv"))}>
                    {x.dropdown}
                  </MenuItem>
                  <MenuItem icon={Link2} onClick={then(() => onAsk("link"))}>
                    {x.link}
                  </MenuItem>
                  <MenuItem icon={MessageSquareText} onClick={then(() => onAsk("note"))}>
                    {x.note}
                  </MenuItem>
                  {rule}
                  <MenuItem icon={Calendar} onClick={then(() => onStamp("today"))}>
                    {x.today}
                  </MenuItem>
                  <MenuItem icon={Calendar} onClick={then(() => onStamp("now"))}>
                    {x.now}
                  </MenuItem>
                </>
              );
            }}
          </Menu>
          <Menu label={x.formatMenu} text={x.formatMenu}>
            {(close) => {
              const then = (fn: () => void) => () => (close(), fn());
              return (
                <>
                  <MenuItem icon={Palette} onClick={then(() => onAsk("cf"))}>
                    {x.cond}
                  </MenuItem>
                  <p className="flex items-center gap-2 px-2 pt-2 text-xs text-muted">
                    <Rows3 className="size-4" aria-hidden /> {x.theme} ({band?.range ?? rangeName(table)})
                  </p>
                  <Colors
                    value={band?.color}
                    none={x.removeBand}
                    onPick={(color) => {
                      close();
                      if (color) book.rule(sheet, "bands", { id: newId(), range: rangeName(table), ...band, color });
                      else if (band)
                        book.set(
                          sheet,
                          "bands",
                          sheet.rules.bands.filter((b) => b !== band),
                        );
                    }}
                  />
                  {rule}
                  <MenuItem icon={Hash} onClick={then(() => onAsk("format"))}>
                    {x.customFormat}
                  </MenuItem>
                  <MenuItem onClick={then(onFit)}>{x.fitCols}</MenuItem>
                  {rule}
                  <MenuItem onClick={then(() => onPaste("values"))}>{x.pasteValues}</MenuItem>
                  <MenuItem icon={Paintbrush2} onClick={then(() => onPaste("format"))}>
                    {x.pasteFormat}
                  </MenuItem>
                  <MenuItem onClick={then(() => onPaste("transposed"))}>{x.pasteTransposed}</MenuItem>
                </>
              );
            }}
          </Menu>
          <Menu label={x.data} text={x.data}>
            {(close) => {
              const then = (fn: () => void) => () => (close(), fn());
              return (
                <>
                  <MenuItem icon={ArrowDownAZ} onClick={then(() => onSort(false))}>
                    {w.sortUp}
                  </MenuItem>
                  <MenuItem icon={ArrowUpAZ} onClick={then(() => onSort(true))}>
                    {w.sortDown}
                  </MenuItem>
                  <MenuItem icon={SortAsc} onClick={then(() => onAsk("sort"))}>
                    {x.sortRange}
                  </MenuItem>
                  {rule}
                  <MenuItem icon={ListFilter} active={!!sheet.filter} onClick={then(onFilter)}>
                    {w.filter}
                  </MenuItem>
                  <MenuItem
                    icon={FilterIcon}
                    active={sheet.local !== undefined}
                    onClick={then(() => {
                      book.setLocal(sheet, sheet.local === undefined ? sheet.filter : undefined);
                    })}
                  >
                    {sheet.local === undefined ? x.filterMine : x.filterShared}
                  </MenuItem>
                  {sheet.filter && (
                    <form
                      className="flex gap-1 p-1"
                      onSubmit={(e) => {
                        e.preventDefault();
                        const name = String(new FormData(e.currentTarget).get("name")).trim();
                        if (!name) return;
                        close();
                        book.set(sheet, "views", [...sheet.views, { id: newId(), name, filter: sheet.filter! }]);
                      }}
                    >
                      <input
                        name="name"
                        className="input h-8 min-w-0 flex-1"
                        placeholder={x.filterSave}
                        aria-label={x.filterName}
                        maxLength={60}
                      />
                      <button className="btn-secondary">{x.save}</button>
                    </form>
                  )}
                  {sheet.views.length > 0 && <p className="px-2 pt-1 text-xs text-muted">{x.filterViews}</p>}
                  {sheet.views.map((v) => (
                    <div key={v.id} className="flex">
                      <MenuItem onClick={then(() => applyView(v))}>{v.name}</MenuItem>
                      <button
                        type="button"
                        aria-label={`${x.delete} ${v.name}`}
                        className="px-2"
                        onClick={() =>
                          book.set(
                            sheet,
                            "views",
                            sheet.views.filter((q) => q.id !== v.id),
                          )
                        }
                      >
                        ×
                      </button>
                    </div>
                  ))}
                  {rule}
                  <MenuItem icon={ChevronDownSquare} onClick={then(() => onAsk("dv"))}>
                    {x.validation}
                  </MenuItem>
                  <MenuItem icon={CopyMinus} onClick={then(() => onAsk("dupes"))}>
                    {x.dupes}
                  </MenuItem>
                  <MenuItem icon={WandSparkles} onClick={then(onTrim)}>
                    {x.trim}
                  </MenuItem>
                  <MenuItem icon={Scissors} onClick={then(() => onAsk("split"))}>
                    {x.split}
                  </MenuItem>
                  {sheet.pivot && (
                    <MenuItem icon={RefreshCw} onClick={then(onRefresh)}>
                      {x.pivotRefresh}
                    </MenuItem>
                  )}
                  {rule}
                  <MenuItem icon={Tag} onClick={then(() => onAsk("names"))}>
                    {x.names}
                  </MenuItem>
                  <MenuItem icon={Lock} onClick={then(() => onAsk("protect"))}>
                    {x.protect}
                  </MenuItem>
                </>
              );
            }}
          </Menu>
        </>
      )}
      <Menu label={x.view} text={x.view}>
        {(close) => {
          const then = (fn: () => void) => () => (close(), fn());
          return (
            <>
              <p className="px-2 pt-1 text-xs text-muted">{x.zoom}</p>
              <div className="grid grid-cols-4 gap-1 p-1">
                {[50, 75, 90, 100, 125, 150, 175, 200].map((z) => (
                  <button
                    key={z}
                    type="button"
                    aria-pressed={view.zoom === z}
                    className="rounded-md border border-line py-1 text-sm aria-pressed:border-brand aria-pressed:text-brand"
                    onClick={then(() => setView({ zoom: z }))}
                  >
                    {z} %
                  </button>
                ))}
              </div>
              <MenuItem
                icon={FunctionSquare}
                active={view.formulas}
                onClick={then(() => setView({ formulas: !view.formulas }))}
              >
                {x.formulas}
              </MenuItem>
              {canEdit && (
                <>
                  <MenuItem
                    icon={Grid3x3}
                    active={!sheet.plain}
                    onClick={then(() => book.set(sheet, "plain", sheet.plain ? null : true))}
                  >
                    {x.gridLines}
                  </MenuItem>
                  {rule}
                  <MenuItem active={sheet.freeze.rows === 1} onClick={then(() => freeze(1, sheet.freeze.cols))}>
                    {x.freezeRow}
                  </MenuItem>
                  <MenuItem active={sheet.freeze.cols === 1} onClick={then(() => freeze(sheet.freeze.rows, 1))}>
                    {x.freezeCol}
                  </MenuItem>
                  <MenuItem onClick={then(() => freeze(range.r1, range.c1))}>{w.freeze}</MenuItem>
                  <MenuItem disabled={!sheet.freeze.rows && !sheet.freeze.cols} onClick={then(() => freeze(0, 0))}>
                    {w.unfreeze}
                  </MenuItem>
                  {hidden.length > 0 && (
                    <>
                      <p className="px-2 pt-2 text-xs text-muted">{x.hiddenSheets}</p>
                      {hidden.map((s) => (
                        <MenuItem key={s.id} icon={Eye} onClick={then(() => onShowSheet(s))}>
                          {s.name}
                        </MenuItem>
                      ))}
                    </>
                  )}
                </>
              )}
              {rule}
              <MenuItem
                icon={Maximize}
                onClick={then(() => {
                  if (document.fullscreenElement) void document.exitFullscreen();
                  else void document.documentElement.requestFullscreen?.().catch(() => undefined);
                })}
              >
                {x.full}
              </MenuItem>
            </>
          );
        }}
      </Menu>
      <Menu label={x.toolsMenu} text={x.toolsMenu}>
        {(close) => (
          <>
            <MenuItem icon={Sigma} onClick={() => (close(), onAsk("stats"))}>
              {x.stats}
            </MenuItem>
            <MenuItem icon={Keyboard} onClick={() => (close(), onAsk("keys"))}>
              {x.shortcuts}
            </MenuItem>
          </>
        )}
      </Menu>
    </div>
  );
}
