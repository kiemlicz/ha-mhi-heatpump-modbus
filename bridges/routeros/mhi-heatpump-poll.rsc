# MHI heat pump (RC-HY40 + MODBUS40M) -> MQTT poller for RouterOS 7 with an RS-485 port (/iot modbus).
# Read-only: function 3 only. Publishes payload schema v1 (see README) for the mhi_heatpump integration.
#
# Each run reads the live registers plus the next few of the rotation, then publishes
#   <baseTopic>/live  and  <baseTopic>/slow
# Schedule it every minute; a run is 22 reads, ~44 s at ~2 s per register (more if another poller shares the bus).
#
# Install: /system script add name=mhi-heatpump-poll source=[/file get mhi-heatpump-poll.rsc contents]
#          /system scheduler add name=mhi-heatpump-poll interval=1m on-event="/system script run mhi-heatpump-poll"

# ---- settings ----
:local broker "mqtt-broker"
:local baseTopic "heatpump/modbus"
:local slave 1
# registers of the rotation read per run (keep a run under its interval)
:local perRun 6
# minutes between runs: the scheduler's interval
:local interval 1
# true: print the messages instead of publishing them (for testing from a terminal)
:local dryRun false

# read every run
:local live {40004;40013;40071;40152;43005;43086;43084;45001;44457;44701;44706;44055;44058;44866;44396;44703}
# read a few per run, in turn (48852 first: word order of 32-bit values)
:local rotation {48852;40067;40185;42100;40014;40121;43009;40012;40033;40195;40070;40072;40147;40625;40626;44230;43013;43189;43091;44483;43097;43555;43556;43514;48206;44775;40782;44699;44700;44059;44060;44061;44362;44363;44977;44978;44979;44702;44867;44065;44075;44069;44071;44073;43081;43239;40755;40083;40081;40079;40997;40995;44874;44878;44879;47137;47007;47011;47015;47019;47041;47043;47044;47045;47046;47047;47048;47049;48132;47375;47376;47370;47371;47387;48043;47206;48072;47138;47377;47300;47301;47214;41772;41773;43001;44014;44331;44032}
# 32-bit registers: read as two words, published under N and N+1
:local wide {44069;44071;44073;43081;43239;40755;40083;40081;40079;40997;40995}
# ---- end of settings ----

# no globals: scheduler runs start with empty ones (RouterOS 7.25)
# a run still going blocks this one: requests would collide on the bus
:if ([:len [/system script job find where script="mhi-heatpump-poll"]] > 1) do={
  :log warning "mhi-heatpump-poll: previous run still busy, skipping"
  :error "busy"
}
# rotation position from the clock: each run reads the next perRun registers
:local run ([:tonum [:totime [/system clock get time]]] / ($interval * 60))

:local hex4 do={
  :local digits "0123456789abcdef"
  :local n [:tonum $1]
  :local out ""
  :for i from=1 to=4 do={ :set out ([:pick $digits ($n % 16)] . $out); :set n ($n / 16) }
  :return $out
}

# reads one register; returns "\"id\":w" (and "\"id+1\":w2" for 32-bit), null on failure
:local readOne do={
  :local count 1
  :if ([:typeof [:find $wide $id]] = "num") do={ :set count 2 }
  :local r
  :do {
    :set r [/iot modbus transceive address=$slave function=3 data=([$hex4 $id] . [$hex4 $count]) as-value]
  } on-error={ :set r [:toarray ""] }
  :local ok (($r->"status") = "ok")
  :local values ($r->"values")
  :local out ""
  :for i from=0 to=($count - 1) do={
    :local w "null"
    :if ($ok && [:len $values] = $count) do={ :set w [:tostr [:pick $values $i]] }
    :if ($i > 0) do={ :set out ($out . ",") }
    :set out ($out . "\"" . ($id + $i) . "\":" . $w)
  }
  :return $out
}

:local started [:timestamp]

:local regs ""
:foreach id in=$live do={
  :local part [$readOne id=$id slave=$slave wide=$wide hex4=$hex4]
  :if ([:len $regs] > 0) do={ :set regs ($regs . ",") }
  :set regs ($regs . $part)
}
:local liveMsg ("{\"v\":1,\"group\":\"live\",\"regs\":{" . $regs . "}}")

:set regs ""
:local n [:len $rotation]
:for k from=0 to=($perRun - 1) do={
  :local id [:pick $rotation ((($run * $perRun) + $k) % $n)]
  :local part [$readOne id=$id slave=$slave wide=$wide hex4=$hex4]
  :if ([:len $regs] > 0) do={ :set regs ($regs . ",") }
  :set regs ($regs . $part)
}
:local slowMsg ("{\"v\":1,\"group\":\"slow\",\"regs\":{" . $regs . "}}")

:if ($dryRun) do={
  :put $liveMsg
  :put $slowMsg
} else={
  /iot mqtt publish broker=$broker topic=($baseTopic . "/live") message=$liveMsg
  /iot mqtt publish broker=$broker topic=($baseTopic . "/slow") message=$slowMsg
}
:log debug ("mhi-heatpump-poll: run took " . ([:timestamp] - $started))
:if ($dryRun) do={ :put ("run took " . ([:timestamp] - $started)) }
