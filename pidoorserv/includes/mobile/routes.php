<?php
declare(strict_types=1);
namespace PiDoors\Mobile;
use PDO, Throwable, JsonException;
if (!defined('PIDOORS_MOBILE_ROUTE')) exit;
require_once __DIR__.'/Lifecycle.php';
header('Content-Type: application/json');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

function reply(array $data, int $status=200): never {
    http_response_code($status);
    header('Content-Type: application/json');
    echo json_encode($data, JSON_THROW_ON_ERROR);
    exit;
}
function refuse(int $status, string $code): never {
    reply(['error'=>$code], $status);
}
function rows(PDO $db, string $sql): array {
    return $db->query($sql)->fetchAll(PDO::FETCH_ASSOC);
}
function positive(mixed $id): int {
    if (!is_int($id) || $id < 1 || $id > 2147483647) refuse(422,'invalid-id');
    return $id;
}
function inputBody(): array {
    if (strtolower(trim(explode(';', $_SERVER['CONTENT_TYPE'] ?? '')[0])) !== 'application/json') {
        refuse(415,'json-required');
    }
    $raw = file_get_contents('php://input',false,null,0,4097);
    if (strlen($raw)>4096) refuse(413,'too-large');
    $body = json_decode($raw, false, 4, JSON_THROW_ON_ERROR);
    if (!is_object($body)) refuse(400,'object-required');
    return (array)$body;
}
function command(PDO $db, string $path, array $body): array {
    $fields = ['reasonCode'];
    $r = ['owner'=>0, 'reason'=>$body['reasonCode'] ?? null];
    if ($path === 'employees') {
        $fields[] = 'label';
        if (!is_string($body['label'] ?? null)) refuse(422,'label');
        $r += ['op'=>'create','label'=>$body['label']];
    } else {
        if (!preg_match('~^(employees|devices|credentials|enrollments)/([1-9][0-9]{0,9})/([a-z]+)$~D',$path,$m)) {
            refuse(404,'route');
        }
        $id = positive((int)$m[2]);
        $op = [
            'employees'=>['deactivate'=>'deactivate','reactivate'=>'reactivate','enrollments'=>'invite'],
            'devices'=>['revoke'=>'lose','credentials'=>'issue'],
            'credentials'=>['suspend'=>'suspend','reinstate'=>'reinstate','revoke'=>'revoke','reissue'=>'reissue'],
            'enrollments'=>['cancel'=>'cancel'],
        ][$m[1]][$m[3]] ?? null;
        if (!$op) refuse(404,'route');
        if (!preg_match('/^"([1-9][0-9]{0,9})"$/D', $_SERVER['HTTP_IF_MATCH'] ?? '', $version)) {
            refuse(428,'revision-required');
        }
        $r['rev'] = positive((int)$version[1]);
        $r['op'] = $op;
        if ($m[1] === 'employees') {
            $r['owner'] = $id;
        } else {
            // The resource family is fixed by the route allowlist. Service locks and rechecks ownership.
            $lookup = $db->prepare("SELECT employee_id FROM m52_{$m[1]} WHERE id=?");
            $lookup->execute([$id]);
            $r['owner'] = (int)$lookup->fetchColumn();
            if (!$r['owner']) refuse(404,'missing');
            $r[$op === 'issue' ? 'device' : 'id'] = $id;
        }
        if ($op === 'reissue') {
            array_push($fields,'deviceId','deviceRevision');
            $r['device'] = positive($body['deviceId'] ?? null);
            $r['deviceRev'] = positive($body['deviceRevision'] ?? null);
        }
        if (in_array($op,['issue','reissue'],true)) {
            $fields[] = 'expiresAt';
            $until = $body['expiresAt'] ?? null;
            if (!is_string($until) || !preg_match('/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/D',$until)) {
                refuse(422,'utc-required');
            }
            $r['until'] = str_replace('T',' ',substr($until,0,-1));
        }
    }
    if (array_diff(array_keys($body),$fields) || !is_string($r['reason'])
        || !in_array($r['reason'],Lifecycle::REASONS[$r['op']],true)) refuse(422,'fields-or-reason');
    return $r;
}

function employee(PDO $db, string $path, string $method): never {
    if (!preg_match('/^Bearer ([a-f0-9]{48})$/D', $_SERVER['HTTP_AUTHORIZATION'] ?? '', $match)) refuse(401,'profile');
    if (isset($_SERVER['HTTP_ORIGIN']) || !empty($_SERVER['HTTP_COOKIE'])) refuse(403,'native-only');
    if (file_get_contents('php://input',false,null,0,1) !== '') refuse(400,'body');
    $profile = $match[1];
    $now = gmdate('Y-m-d H:i:s');
    $find = $db->prepare("SELECT id,employee_id FROM m52_enrollments
        WHERE verifier_digest=? AND state='pending' AND expires_at>UTC_TIMESTAMP()");
    $find->execute([hash('sha256',$profile,true)]);
    $pending = $find->fetch(PDO::FETCH_ASSOC);
    $rotation = [];
    if ($method === 'POST') {
        if (!$pending) refuse(401,'invitation');
        $id = (int)$pending['id'];
        $owner = (int)$pending['employee_id'];
        if ($path !== "/api/v1/me/enrollments/$id/accept") refuse(404,'route');
        $result = (new Lifecycle($db,$now))->apply(['employee',$owner],"accept-$id",[
            'op'=>'accept','owner'=>$owner,'id'=>$id,'rev'=>1,'proof'=>$profile,
            'identity'=>true,'binding'=>true,
        ]);
        $profile = $result['sessionProfile'];
        $rotation = ['sessionProfile'=>$profile];
        $pending = false;
    } elseif ($path !== '/api/v1/me/state') refuse(404,'route');

    $db->beginTransaction();
    if ($pending) {
        $find->execute([hash('sha256',$profile,true)]);
    } else {
        $find = $db->prepare("SELECT d.enrollment_id AS id,d.employee_id FROM m58_profiles p
            JOIN m52_devices d ON d.id=p.device_id WHERE p.digest=? AND p.revoked_at IS NULL
            AND p.expires_at>UTC_TIMESTAMP() AND d.state='bound'");
        $find->execute([hash('sha256',$profile,true)]);
    }
    $scope = $find->fetch(PDO::FETCH_ASSOC);
    if (!$scope) refuse(401,'profile');
    $invitation = $scope['id'];
    $owner = $scope['employee_id'];
    $read = $db->prepare("SELECT i.id,e.label,e.enabled,i.state AS invitation,i.expires_at AS deadline,
        d.id AS device,d.state AS deviceState FROM m52_employees e
        JOIN m52_enrollments i ON i.employee_id=e.id
        LEFT JOIN m52_devices d ON d.enrollment_id=i.id AND d.employee_id=e.id
        WHERE i.id=? AND e.id=?");
    $read->execute([$invitation,$owner]);
    $row = $read->fetch(PDO::FETCH_ASSOC);
    if (!$row || !$row['enabled']) refuse(403,'disabled');
    unset($row['enabled']);
    if ($row['invitation']==='pending' && $row['deadline'] <= $now) $row['invitation']='expired';
    $read = $db->prepare("SELECT id,state,revision,expires_at AS expires FROM m52_credentials
        WHERE employee_id=? AND device_id=? ORDER BY
        CASE WHEN state IN ('active','suspended') THEN 0 ELSE 1 END,
        (SELECT MAX(event_id) FROM m52_events WHERE subject_kind='credential'
            AND subject_id=m52_credentials.id) DESC LIMIT 1");
    $read->execute([$owner,$row['device']]);
    $card = $read->fetch(PDO::FETCH_ASSOC) ?: null;
    if ($card && $card['state']!=='revoked' && $card['expires'] <= $now) $card['state']='expired';
    $db->commit();
    reply($rotation+$row+['credential'=>$card,'enforcement'=>false]);
}

$path = $_SERVER['REQUEST_URI'];
$method = $_SERVER['REQUEST_METHOD'];
if (!is_file(__DIR__.'/enabled')) refuse(404,'disabled');
if (($_SERVER['HTTPS'] ?? '') !== 'on') refuse(403,'https-required');
if (!in_array($method,['GET','POST'],true)) refuse(405,'method');
if ($_GET || str_contains($path,'?')) refuse(400,'query');
try {
    $db = $pdo_access;
    $db->exec("SET time_zone='+00:00', sql_mode='STRICT_ALL_TABLES'");
    if (str_starts_with($path,'/api/v1/me/')) employee($db,$path,$method);
    if (isset($_SERVER['HTTP_AUTHORIZATION'])) refuse(403,'session-only');
    secure_session_start($config);
    require_admin_auth();
    if ($method === 'POST') {
        if (($_SERVER['HTTP_ORIGIN'] ?? '') !== 'https://'.$_SERVER['HTTP_HOST']) refuse(403,'origin');
        require_csrf();
    }
    $actor = (int)$_SESSION['user_id'];
    session_write_close();
    if ($method === 'GET') {
        if ($path === '/api/v1/admin/capabilities') reply(['enabled'=>true]);
        if ($path !== '/api/v1/admin/employees') refuse(404,'outside-lab');
        $db->beginTransaction();
        $data = [
            'employees'=>rows($db,'SELECT e.id,e.label,e.enabled,e.revision,
                (SELECT COUNT(*) FROM m52_card_links l JOIN cards c ON c.id=l.card_pk
                 WHERE l.employee_id=e.id AND c.active=1) AS activeCards FROM m52_employees e ORDER BY e.id'),
            'devices'=>rows($db,'SELECT id,employee_id,state,revision FROM m52_devices ORDER BY id'),
            'credentials'=>rows($db,'SELECT id,employee_id,device_id,IF(state IN (\'active\',\'suspended\') AND expires_at<=UTC_TIMESTAMP(),\'expired\',state) AS state,revision,expires_at,replaces_id FROM m52_credentials ORDER BY id'),
            'enrollments'=>rows($db,'SELECT id,employee_id,IF(state=\'pending\' AND expires_at<=UTC_TIMESTAMP(),\'expired\',state) AS state,revision,expires_at FROM m52_enrollments ORDER BY id DESC'),
            'events'=>rows($db,'SELECT event_id,subject_kind,subject_id,action_name,reason_code,correlation_id
                FROM m52_events ORDER BY event_id DESC LIMIT 20'),
            'enforcement'=>false,
        ];
        $db->commit();
        reply($data);
    }
    $prefix = '/api/v1/admin/';
    if (!str_starts_with($path,$prefix) || $_GET) refuse(404,'route');
    $key = $_SERVER['HTTP_IDEMPOTENCY_KEY'] ?? '';
    if (!preg_match('/^[a-zA-Z0-9_-]{1,64}$/D',$key)) refuse(400,'idempotency-key');
    $request = command($db,substr($path,strlen($prefix)),inputBody());
    if ($request['op']==='invite') $request['verified'] = true;
    $result = (new Lifecycle($db,gmdate('Y-m-d H:i:s')))->apply(['panel',$actor],$key,$request);
    $handoff = [];
    if (isset($result['invitationCode'])) {
        $handoff['invitationCode'] = $result['invitationCode'];
        unset($result['invitationCode']);
    }
    reply($handoff+['receipt'=>$result,'historical'=>true,'enforcement'=>false],
        in_array($request['op'],['create','issue','invite','reissue'],true) ? 201 : 200);
} catch (JsonException) {
    refuse(400,'json');
} catch (Refusal $e) {
    refuse(match($e->getMessage()) {
        'missing'=>404, 'forbidden'=>403, 'stale'=>412, 'fictional-only','deadline','reason'=>422,
        default=>409,
    },$e->getMessage());
} catch (Throwable) {
    refuse(503,'mobile-unavailable');
}
