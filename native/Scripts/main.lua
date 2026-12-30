-- Optional companion for Clear. No world scan, mesh polling or timer per cell.
local path="/Game/Mods/WhiskerClear/BP_MapLoad.BP_MapLoad_C"
local function log(s) print("[ClearRefresh] "..s.."\n") end
local function valid(o) return o and o:IsValid() end
local mod,lookup,attempts,bridge,disabled=nil,false,0,nil,false
local function find()
    for _,o in ipairs(FindAllOf("BP_MapLoad_C") or {}) do
        if valid(o) and o:GetClass():GetFullName():find(path,1,true)
            and valid(o.Sys) and type(o.ClearCutSequence)=="number" then return o end
    end
end
local function step()
    if lookup then
        attempts=attempts+1
        if attempts%4~=1 then return end
        mod=find()
        if mod or attempts>=240 then lookup=false end
        if mod then
            if not bridge then
                local file=assert(package.searchpath("clearrefresh",package.cpath))
                bridge=assert(package.loadlib(file,"luaopen_clearrefresh"))
            end
            mod.ClearNativeReady=true
            log("Connected, native surfaces enabled")
        end
    end
    if not valid(mod) then mod=nil;return end
    local seq=mod.ClearCutSequence
    if seq==0 or seq==mod.ClearCutAck then return end
    local sys=mod.Sys
    if not valid(sys) or not valid(sys.m_tiledTerrain) then return end
    local cells=mod.ClearCutCells
    local n=#cells
    if n<1 then return end
    local a,b=sys:GetAddress(),sys.m_tiledTerrain:GetAddress()
    local total
    for i=1,n do
        total=bridge(a,b,cells[i])
        if not total or total<0 then error("incompatible terrain or module "..tostring(total)) end
    end
    mod.ClearCutAck=seq
    log("batch="..seq.." cuts="..n.." pending="..total)
end
NotifyOnNewObject(path,function() lookup=true;attempts=0 end)
LoopInGameThreadWithDelay(100,function()
    if disabled or (not lookup and not mod) then return end
    local ok,err=pcall(step)
    if not ok then
        disabled=true
        if valid(mod) then mod.ClearNativeReady=false end
        log("Disabled for this session: "..tostring(err))
    end
end)
log("Waiting for Clear")
