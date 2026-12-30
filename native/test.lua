-- Run with Lua 5.4 from this directory.
local function run(fail)
    local notify,tick,log,calls=nil,nil,{},{}
    local valid=true
    local function object(t)
        t.IsValid=function()return valid end
        t.GetAddress=function()return 123 end
        return t
    end
    local actor=object{Sys=object{m_tiledTerrain=object{}},ClearCutCells={},ClearCutSequence=0,ClearCutAck=0}
    actor.GetClass=function()return {GetFullName=function()return "BlueprintGeneratedClass /Game/Mods/WhiskerClear/BP_MapLoad.BP_MapLoad_C" end} end
    local env=setmetatable({print=function(s)log[#log+1]=s end,
        FindAllOf=function()return {actor} end,
        NotifyOnNewObject=function(_,f)notify=f end,
        LoopInGameThreadWithDelay=function(_,f)tick=f end,
        package={searchpath=function()return "stub" end,loadlib=function()return function(a,b,c)
            assert(a==123 and b==123)
            calls[#calls+1]=c
            return #calls==fail and -2 or 7
        end end}}, {__index=_G})
    assert(loadfile("Scripts/main.lua","t",env))()
    tick(); notify(); tick(); assert(#calls==0 and actor.ClearNativeReady)
    actor.ClearCutSequence=1
    actor.ClearCutCells={12,13,14}
    tick();tick()
    assert(actor.ClearCutAck==(fail==1 and 0 or 1))
    if fail==1 then assert(#calls==1 and not actor.ClearNativeReady);return end
    assert(table.concat(calls,",")=="12,13,14")
    actor.ClearCutSequence=3
    actor.ClearCutCells={23,24}
    tick();tick()
    assert(actor.ClearCutAck==3 and table.concat(calls,",")=="12,13,14,23,24")
    -- Simulate a four-deep cut in two adjacent columns of a 10x10 map.
    -- Both columns share refresh neighbors. Keep every level in order.
    actor.ClearCutSequence=4
    actor.ClearCutCells={542,442,342,242,543,443,343,243}
    tick();tick()
    if fail==8 then
        assert(actor.ClearCutAck==3 and not actor.ClearNativeReady and #calls==8)
        assert(calls[8]==342)
        return
    end
    assert(actor.ClearCutAck==4 and actor.ClearNativeReady)
    assert(table.concat(calls,",",6)=="542,442,342,242,543,443,343,243")
    -- Five columns on the lab ledge, four levels each, in one confirmation.
    actor.ClearCutSequence=5
    actor.ClearCutCells={}
    for y=249,253 do
        for z=26,23,-1 do
            table.insert(actor.ClearCutCells,146+512*(y+512*z))
        end
    end
    tick();tick()
    assert(actor.ClearCutAck==5 and #calls==33)
    for i=1,20 do assert(calls[13+i]==actor.ClearCutCells[i]) end
    valid=false;tick();assert(#calls==33)
end
run(false);run(1);run(8)
print("Batch, repeat, outstanding edits, adjacent stacks, 5x4 rectangle, invalid actor and refusal passed")
