<?php
// Aviation weather lookups for the Fairbanks Weather app (v1.3.9).
// Thin, rate-limited wrapper around /opt/fbx-weather/app/avapi.py (which caches upstream data for 5-10 minutes).
// Sources: NOAA Aviation Weather Center, FreeFlightMap (NOTAMs), api.weather.gov, OurAirports. Not for flight planning.
header('Content-Type: application/json; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

function out($arr, $code = 200) { http_response_code($code); echo json_encode($arr, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE); exit; }
function clean($s, $max = 60) {
    $s = trim((string)$s);
    if (strlen($s) > $max) $s = substr($s, 0, $max);
    return preg_replace('/[^A-Za-z0-9 ,.\-\/\x{2019}\x27]/u', '', $s);
}
$STATE = '/opt/fbx-weather/state/avcache';
@mkdir($STATE, 0775, true);

$a = $_GET['a'] ?? '';
if (!in_array($a, ['search', 'wx', 'plan', 'ids'], true)) out(['ok' => false, 'error' => 'bad request'], 400);

// ---- rate limits: per client and global, fixed one-minute windows
function bump($file, $limit) {
    $fh = @fopen($file, 'c+');
    if (!$fh) return true;
    flock($fh, LOCK_EX);
    $now = time();
    $d = json_decode(stream_get_contents($fh), true);
    if (!is_array($d) || ($d['w'] ?? 0) != intdiv($now, 60)) $d = ['w' => intdiv($now, 60), 'n' => 0];
    $d['n']++;
    ftruncate($fh, 0); rewind($fh); fwrite($fh, json_encode($d));
    flock($fh, LOCK_UN); fclose($fh);
    return $d['n'] <= $limit;
}
$ip = $_SERVER['HTTP_CF_CONNECTING_IP'] ?? ($_SERVER['REMOTE_ADDR'] ?? 'x');
$heavy = ($a === 'wx' || $a === 'plan');
$ok = bump("$STATE/rl-g-" . ($heavy ? 'h' : 's') . '.json', $heavy ? 120 : 1200)
   && bump("$STATE/rl-" . substr(sha1($ip . ($heavy ? 'h' : 's')), 0, 16) . '.json', $heavy ? 20 : 120);
if (!$ok) { header('Retry-After: 30'); out(['ok' => false, 'error' => 'Too many requests. Wait a few seconds and try again.'], 429); }

// ---- build the request
$req = ['a' => $a];
if ($a === 'search') { $req['q'] = clean($_GET['q'] ?? '', 40); }
elseif ($a === 'wx') { $req['id'] = strtoupper(clean($_GET['id'] ?? '', 8)); }
elseif ($a === 'ids') { $req['ids'] = array_slice(array_filter(array_map(fn($x) => strtoupper(clean($x, 8)), explode(',', $_GET['ids'] ?? ''))), 0, 12); }
else {
    $req['from'] = clean($_GET['from'] ?? '', 40);
    $req['to'] = clean($_GET['to'] ?? '', 40);
    $via = [];
    foreach (explode(';', (string)($_GET['via'] ?? '')) as $v) { $v = clean($v, 40); if ($v !== '') $via[] = $v; }
    $req['via'] = array_slice($via, 0, 6);
    if (isset($_GET['depart']) && is_numeric($_GET['depart'])) $req['depart'] = (float)$_GET['depart'];
    if (isset($_GET['speed']) && is_numeric($_GET['speed'])) $req['speed'] = (float)$_GET['speed'];
    if ($req['from'] === '' || $req['to'] === '') out(['ok' => false, 'error' => 'Enter an origin and a destination.'], 400);
}

// ---- at most 3 lookups at once (small server)
$slot = null;
for ($i = 0; $i < 3 && !$slot; $i++) {
    $fh = fopen("$STATE/slot$i.lock", 'c');
    if ($fh && flock($fh, LOCK_EX | LOCK_NB)) $slot = $fh;
}
if (!$slot) { header('Retry-After: 5'); out(['ok' => false, 'error' => 'Busy. Try again in a few seconds.'], 503); }

$cmd = 'timeout 50 python3 /opt/fbx-weather/app/avapi.py ' . escapeshellarg(json_encode($req)) . ' 2>/dev/null';
$res = shell_exec($cmd);
flock($slot, LOCK_UN);
$j = json_decode((string)$res, true);
if (!is_array($j)) out(['ok' => false, 'error' => 'The lookup did not finish. Try again in a minute.'], 502);
if ($a === 'search') header('Cache-Control: public, max-age=300');
echo json_encode($j, JSON_UNESCAPED_SLASHES | JSON_UNESCAPED_UNICODE);
