-- overlay: config/multiap_work_mode_menu.lua
-- Muc dich:
--   1) them khu vuc "Band selection" (Internet_Wlan_APChoose_t.lp)
--      vao trang ssmWlanAP (tab do WiFi) giong H196A.
--   2) khoi phuc khu vuc "Wireless Configuration Sync"
--      (Internet_Wlan_Synchroniz_t.lp) bi vendor bo mat: ham goc
--      remove() trang roi newPage() lai chi voi 3 area.
-- File goc (bytecode) duoc giu nguyen va nap qua loadfile.
local f = assert(loadfile("/usercfg/features/30_bandselect/multiap_work_mode_menu.orig.lua"))
local mod = f()
local orig = mod.workmode_menu
local function addArea(dmenu, area, backend, before, after)
  local a = dmenu:newArea({ area = area, backendFile = backend })
  if before ~= nil then
    a:insertBefore("ssmWlanAP", before)
  else
    a:insertAfter("ssmWlanAP", after)
  end
end
return {
  workmode_menu = function(dmenu, filterfunctbl)
    local ret = orig(dmenu, filterfunctbl)
    local page = dmenu:findMenu("ssmWlanAP")
    if page ~= nil and page.isFake ~= true then
      local function have(area)
        local e = page:findArea(area)
        return e ~= nil and e.isFake ~= true
      end
      if not have("Internet_Wlan_APChoose_t.lp") then
        addArea(dmenu, "Internet_Wlan_APChoose_t.lp",
                {"Internet_Wlan_APChoose_lua.lua"},
                "Internet_Wlan_Profile_t.lp", nil)
      end
      if not have("Internet_Wlan_Synchroniz_t.lp") then
        addArea(dmenu, "Internet_Wlan_Synchroniz_t.lp",
                {"Internet_Wlan_Synchroniz_lua.lua"},
                nil, "Internet_Wlan_InputAP_t.lp")
      end
    end
    return ret
  end
}
