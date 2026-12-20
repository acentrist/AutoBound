-- Natural 3x3 grid evaluation. Preserve the actual line sequence and distinguish
-- a successful jackpot claim from selection of a Prism-eligible payout step.
local function labSlot()
 local b,ui=field(41)
 ui.battlefield=b
 ui.slot=copy(C.slot)
 ui.slot.cols=3;ui.slot.rows=3;ui.slot.columns=3
 local s=S.new(ui)
 s.ui=ui
 s:initGrid()
 return s,b,ui
end

local ordinary={"W","A","S","M","H","D"}
local function gridString(grid)
  local s=""
  for _,row in ipairs(grid) do
    for _,sym in ipairs(row) do s=s..(sym=="Joker" and "J" or sym) end
  end
  return s
end
local function unpackGrid(code)
  local g=board(code)
  for _,row in ipairs(g)do
    for i,sym in ipairs(row)do if sym=="J"then row[i]="Joker"end end
  end
  return g
end
local function payout(code,subset,reverse)
  local s=labSlot()
  s.grid=unpackGrid(code)
  local v=s:evaluateWin()
  local seq={steps={}}
  local lines=v.winningLines or {}
  for j=1,#lines do
    local i=lines[reverse and (#lines+1-j) or j]
    if not subset or math.floor(subset/2^(i-1))%2==1 then
      seq.steps[#seq.steps+1]={lineId=i,sym=v.symbolsByLine[i]}
    end
  end
  local row={code=code,steps=seq.steps,flag=s:hasJackpotResult(),grid=S.isJackpotGrid(s.grid)}
  row.award=s:sequenceJackpot(seq)
  row.prism=s:jackpotPrismStep(seq)
  row.repeatClaim=s:sequenceJackpot({steps=copy(seq.steps)})
  return row
end
suites.jackpot_payout=function()
  local out={patterns={},subsets={},cases={}}
  for _,sym in ipairs(ordinary)do
    local rows={};out.patterns[sym]=rows
    for mask=0,511 do
      local code=""
      for i=0,8 do code=code..(math.floor(mask/2^i)%2==0 and sym or "J") end
      local row=payout(code)
      row.steps=nil
      rows[#rows+1]=row
    end
  end
  for _,code in ipairs({"WWWWWWWWW","JJJJWJJJJ","WJJJJJJJJ","JJJJJJJJJ"})do
    local rows={};out.subsets[code]=rows
    for mask=0,255 do
      local row=payout(code,mask,false)
      local back=payout(code,mask,true)
      rows[#rows+1]={mask=mask,award=row.award,prism=row.prism,reversed=back.prism,reverseAward=back.award}
    end
  end
  for _,code in ipairs({"WWWWWWWWW","WWWWWWWWA","JJJJJJJWA","WJJJJJJJJ","JJJJJJJJJ","WWJWWWJWW",
                         "WWJMJJSJJ","WWJJJAWWJ","WWWMHHADS","JJJJWJJJJ","WWAWWWWAA","WASMDHAWM"}) do
    out.cases[code]=payout(code)
  end
  return out
end
