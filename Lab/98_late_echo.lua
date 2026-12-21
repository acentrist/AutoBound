-- Does selecting Echo Mirror after a blank still resolve a paid failure?
-- Compare no action, a shifted column and a Blast before the selection.
do
local first={"DSWSDWSHS","WASMDHAWM","WWAAMWHDW","WWWAMDHAS","WAWASMWHD","WAWMWASWD"}
local last={"DHAMAHHHH","WWAAMWHDW","WASMDHAWM"}
local function trial(build,col,kind,free,ending,code,second)
 local s=build({from=41})
 local slot,env,b=s.slot,s.env,s.b
 local r={col=col,kind=kind,free=free,ending=ending,code=code,last=second}
 local fixed=code
 if kind=="immediate"then K.select(copy(K.getById("08")),b)end
 local begin=slot.startSpin
 slot.startSpin=function(self,...)
    forceGrid(self._coreSpinMods,fixed)
    return begin(self,...)
 end
 local function play(d)
    local count=env.spinCount
    d.before=env.jungsu
    d.start=s.start(false)
    d.admit=env.jungsu
    if not d.start then return end
    for i=1,35 do slot:update(.1)end
    Journey.reveal(s,{},count)
    d.shown=env.jungsu
    local res=s.drain()
    d.lines=#res.calls;d.draw=res.code
    d.after=env.jungsu
 end
 env.freeSpinCredits=free and 1 or 0
 r.first={}
 play(r.first)
 if col>0 then
    r.ready=s.nudge(col)
    if r.ready then
       r.used=slot:nudgeColumn(col,{waveId=41,spentNudge=true,direction=1,cycle=false})
       s.ui._nudgeUsedWaveId=41;s.ui._nudgeUsedSpinWaveId=41;s.ui._nudgeUsedSpinIndex=env.spinsInWave
    end
 elseif col<0 then
    r.target=code=="DSWSDWSHS"and "S" or "W"
    r.ready=M.blastable(slot.grid,r.target)and env.canUseBlastNow()or false
    if r.ready then
       r.used=slot:startBlast(r.target,{waveId=41})
       s.ui._blastUsedWaveId=41
    end
 end
 if r.ready then
    assert(r.used)
    for i=1,35 do slot:update(.1)end
    local m=s.drain()
    r.reel={code=m.code,n=#m.calls,initial=m.initial,after=env.jungsu}
 end
 if kind=="late"then K.select(copy(K.getById("08")),b)end
 r.selected=env.jungsu
 s.update(1/60)
 r.check=env.jungsu
 fixed=second
 if ending~="entry"then
    if ending=="free"then env.freeSpinCredits=1 end
    if ending=="poor"then env.coins=0 end
    r.second={}
    play(r.second)
 end
 r.final=env.jungsu
 if ending=="entry"or ending=="poor"then
    s.request(true);r.enter=s.enter(area())
    r.battle=env.jungsu
 end
 return r
end
suites.echo_late=function()
 local rows={}
 for col=-1,3 do
    Journey.profile(col<0 and "blast"or "nudge","full",function(build)
       for _,kind in ipairs({"never","immediate","late"})do
         for _,free in ipairs({true,false})do
          for _,ending in ipairs({"cash","free","entry","poor"})do
           for _,code in ipairs(first)do
            for _,second in ipairs(last)do
              if col==0 and (ending=="cash"or ending=="free"or second==last[1])or
                 col~=0 and (ending=="cash"or ending=="entry")and second==last[1]then
                 rows[#rows+1]=seeded(945,trial,build,col,kind,free,ending,code,second)
              end
            end
           end
          end
         end
       end
    end)
 end
 return rows
end
end
