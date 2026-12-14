<?php
declare(strict_types=1);
namespace PiDoors\Mobile;
use PDO, PDOStatement, Throwable, DateTimeImmutable, DateTimeZone, RuntimeException;

// Synthetic state only. No access decisions.
final class Refusal extends RuntimeException {}

final class Lifecycle
{
    private array $events = [];
    private string $reason;
    public const REASONS = [
        'create'=>['onboarding'], 'invite'=>['onboarding','replacement'],
        'cancel'=>['withdrawn'], 'issue'=>['onboarding'], 'suspend'=>['review','lost'],
        'reinstate'=>['reviewed'], 'revoke'=>['retired','lost'], 'lose'=>['lost','retired'],
        'reissue'=>['replacement'], 'deactivate'=>['offboarding'], 'reactivate'=>['return'],
    ];

    public function __construct(private PDO $db, private string $now) {}

    private function query(string $sql, array $params = []): PDOStatement
    {
        $stmt = $this->db->prepare($sql);
        $stmt->execute($params);
        return $stmt;
    }

    private function one(string $sql, array $params): array
    {
        return $this->query($sql, $params)->fetch(PDO::FETCH_ASSOC) ?: throw new Refusal('missing');
    }

    private function record(string $type, int $id, int $rev, string $action, ?string $before, string $after): void
    {
        $this->events[] = [$type, $id, $rev, $action, $before, $after, $this->now, $this->reason];
    }

    // All requests acquire panel (when applicable), then employee, then owned resources.
    private function authorize(array $actor, string $op, int $owner): ?array
    {
        [$kind, $id] = $actor;
        if ($op === 'accept') {
            if ($kind !== 'employee' || $id !== $owner) throw new Refusal('forbidden');
        } elseif (in_array($op,['expireInvite','expire'],true)) {
            if ($kind !== 'system' || $id !== 0) throw new Refusal('forbidden');
        } elseif ($kind === 'panel') {
            $user = $this->one('SELECT admin,active FROM users.users WHERE id=? FOR UPDATE', [$id]);
            if (!$user['admin'] || !$user['active']) throw new Refusal('forbidden');
        } else {
            throw new Refusal('forbidden');
        }
        if ($op === 'create') return null;
        $employee = $this->one('SELECT * FROM m52_employees WHERE id=? FOR UPDATE', [$owner]);
        if (!$employee['enabled'] && $kind !== 'panel') throw new Refusal('disabled');
        return $employee;
    }

    public function apply(array $actor, string $key, array $request): array
    {
        $this->events = [];
        if (!preg_match('/^[a-zA-Z0-9_-]{1,64}$/D', $key)) throw new Refusal('key');
        $op = $request['op'];
        $owner = $request['owner'];
        $requestForDigest = $request;
        unset($requestForDigest['proof']);
        ksort($requestForDigest);
        $digest = hash('sha256', json_encode($requestForDigest, JSON_THROW_ON_ERROR), true);
        $this->db->beginTransaction();
        try {
            $employee = $this->authorize($actor, $op, $owner);
            $this->reason = $actor[0] === 'panel' ? ($request['reason'] ?? '') : 'automatic';
            if ($actor[0] === 'panel' && !in_array($this->reason, self::REASONS[$op] ?? [], true)) {
                throw new Refusal('reason');
            }
            if ($op === 'accept' && (($request['identity'] ?? false) !== true
                || ($request['binding'] ?? false) !== true || empty($request['proof']))) {
                throw new Refusal('proof');
            }
            $prior = $this->query('SELECT request_digest,response_json FROM m52_operations
                WHERE actor_kind=? AND actor_id=? AND request_id=? FOR UPDATE',
                [...$actor, $key])->fetch(PDO::FETCH_ASSOC);
            if ($prior) {
                if ($op === 'accept') throw new Refusal('consumed');
                if (!hash_equals($prior['request_digest'], $digest)) throw new Refusal('key-conflict');
                $result = json_decode($prior['response_json'], true, flags: JSON_THROW_ON_ERROR);
            } else {
                // Only an already authorized panel receipt can outlive deactivation.
                if ($employee && !$employee['enabled'] && $op !== 'reactivate') throw new Refusal('disabled');
                $this->now = gmdate('Y-m-d H:i:s');
                if ($op === 'invite') {
                    $invitation = bin2hex(random_bytes(24));
                    $request['proof'] = $invitation;
                    $request['until'] = gmdate('Y-m-d H:i:s', time()+900);
                }
                if (in_array($op, ['issue','reissue'], true)) {
                    $due = $this->query("SELECT * FROM m52_credentials WHERE employee_id=? AND state IN ('active','suspended')
                        AND expires_at<=? ORDER BY id FOR UPDATE", [$owner,$this->now])->fetchAll(PDO::FETCH_ASSOC);
                    foreach ($due as $old) $this->move('credential',$old,'expire','expired');
                }
                $result = $this->change($request, $employee);
                if ($op === 'accept') {
                    $session = bin2hex(random_bytes(24));
                    $this->query("INSERT INTO m58_profiles(device_id, digest, expires_at) VALUES (?,?,?)",
                        [$result['device'],hash('sha256',$session,true),gmdate('Y-m-d H:i:s',time()+3600)]);
                }
                $cid = bin2hex(random_bytes(16));
                $result['correlation'] = $cid;
                $this->query('INSERT INTO m52_operations VALUES (?,?,?,?,?,?,?)',
                    [$cid,...$actor,$key,$digest,json_encode($result, JSON_THROW_ON_ERROR),$this->now]);
                $insert = 'INSERT INTO m52_events VALUES (NULL,?,?,?,?,?,?,?,?,?)';
                foreach ($this->events as $event) {
                    $this->query($insert, [$cid,...$event]);
                }
            }
            $this->db->commit();
            if (isset($invitation)) $result['invitationCode'] = $invitation;
            if (isset($session)) $result['sessionProfile'] = $session;
            return $result;
        } catch (Throwable $error) {
            if ($this->db->inTransaction()) $this->db->rollBack();
            throw $error;
        }
    }

    private function owned(string $table, int $id, int $owner): array
    {
        // Only internal table constants reach this method.
        return $this->one("SELECT * FROM m52_$table WHERE id=? AND employee_id=? FOR UPDATE", [$id,$owner]);
    }

    private function revision(array $row, array $r): void
    {
        if ($row['revision'] !== $r['rev']) throw new Refusal('stale');
    }

    private function move(string $type, array $row, string $op, string $state): array
    {
        $id = $row['id'];
        $next = $row['revision'] + 1;
        $this->query("UPDATE m52_{$type}s SET state=?,revision=? WHERE id=?", [$state,$next,$id]);
        $this->record($type,$id,$next,$op,$row['state'],$state);
        return ['id'=>$id,'rev'=>$next,'state'=>$state];
    }

    private function retire(array $device): array
    {
        if ($device['state'] !== 'bound') throw new Refusal('terminal');
        $rows = $this->query("SELECT * FROM m52_credentials WHERE device_id=?
            AND state IN ('active','suspended') ORDER BY id FOR UPDATE", [$device['id']])->fetchAll(PDO::FETCH_ASSOC);
        foreach ($rows as $row) {
            $this->move('credential',$row,'revoke','revoked');
        }
        $this->query('UPDATE m58_profiles SET revoked_at=? WHERE device_id=?',[$this->now,$device['id']]);
        return $this->move('device',$device,'revoke','revoked');
    }

    private function change(array $r, ?array $employee): array
    {
        $op = $r['op'];
        $owner = $r['owner'];
        if ($op === 'create') {
            if ($owner !== 0 || !preg_match('/^Fictional [A-Za-z ]{1,60}$/D', $r['label'])) {
                throw new Refusal('fictional-only');
            }
            $this->query('INSERT INTO m52_employees(label) VALUES (?)', [$r['label']]);
            $id = (int)$this->db->lastInsertId();
            $this->record('employee',$id,1,$op,null,'enabled');
            return ['id'=>$id,'rev'=>1];
        }
        if ($op === 'deactivate' || $op === 'reactivate') {
            $this->revision($employee,$r);
            $enable = $op === 'reactivate';
            if ((bool)$employee['enabled'] === $enable) throw new Refusal('state');
            if (!$enable) {
                $pending = $this->query("SELECT * FROM m52_enrollments WHERE employee_id=?
                    AND state='pending' FOR UPDATE", [$owner])->fetchAll(PDO::FETCH_ASSOC);
                foreach ($pending as $row) $this->move('enrollment',$row,'cancel','canceled');
                $devices = $this->query("SELECT * FROM m52_devices WHERE employee_id=?
                    AND state='bound' ORDER BY id FOR UPDATE", [$owner])->fetchAll(PDO::FETCH_ASSOC);
                foreach ($devices as $device) $this->retire($device);
            }
            $this->query('UPDATE m52_employees SET enabled=?, revision=revision+1 WHERE id=?', [(int)$enable,$owner]);
            $this->record('employee',$owner,$r['rev']+1,$op,$enable?'disabled':'enabled',$enable?'enabled':'disabled');
            return ['id'=>$owner,'rev'=>$r['rev']+1];
        }
        if ($op === 'invite') {
            $this->revision($employee,$r);
            if (($r['verified'] ?? false) !== true || empty($r['proof'])) throw new Refusal('proof');
            $this->deadline($r['until']);
            $pending = $this->query("SELECT * FROM m52_enrollments WHERE employee_id=?
                AND state='pending' FOR UPDATE", [$owner])->fetch(PDO::FETCH_ASSOC);
            if ($pending) {
                if ($pending['expires_at'] > $this->now) throw new Refusal('duplicate');
                $this->move('enrollment',$pending,'expire','expired');
            }
            $this->query("INSERT INTO m52_enrollments(employee_id,verifier_digest,expires_at,state)
                VALUES (?,?,?,'pending')", [$owner,hash('sha256',$r['proof'],true),$r['until']]);
            $id = (int)$this->db->lastInsertId();
            $this->record('enrollment',$id,1,$op,null,'pending');
            return ['id'=>$id,'rev'=>1];
        }
        if (in_array($op,['accept','cancel','expireInvite'],true)) {
            $row = $this->owned('enrollments',$r['id'],$owner);
            $this->revision($row,$r);
            if ($row['state'] !== 'pending') throw new Refusal('terminal');
            $due = $row['expires_at'] <= $this->now;
            if ($op === 'expireInvite' && $due) return $this->move('enrollment',$row,'expire','expired');
            if ($due) throw new Refusal('expired');
            if ($op === 'cancel') return $this->move('enrollment',$row,$op,'canceled');
            if ($op !== 'accept' || !hash_equals($row['verifier_digest'],hash('sha256',$r['proof'],true))) {
                throw new Refusal('proof');
            }
            $this->move('enrollment',$row,$op,'accepted');
            $this->query("INSERT INTO m52_devices(employee_id,enrollment_id,state) VALUES (?,?,'bound')",
                [$owner,$row['id']]);
            $id = (int)$this->db->lastInsertId();
            $this->record('device',$id,1,'bind',null,'bound');
            return ['device'=>$id,'rev'=>1];
        }
        if ($op === 'lose') {
            $device = $this->owned('devices',$r['id'],$owner);
            $this->revision($device,$r);
            return $this->retire($device);
        }
        return $this->credential($r);
    }

    private function deadline(string $until): void
    {
        $date = DateTimeImmutable::createFromFormat('!Y-m-d H:i:s', $until, new DateTimeZone('UTC'));
        if (!$date || $date->format('Y-m-d H:i:s') !== $until || $until <= $this->now) {
            throw new Refusal('deadline');
        }
    }

    private function credential(array $r): array
    {
        $op = $r['op'];
        $owner = $r['owner'];
        if ($op === 'issue' || $op === 'reissue') {
            $device = $this->owned('devices',$r['device'],$owner);
            if ($device['state'] !== 'bound') throw new Refusal('device');
            $previous = null;
            if ($op === 'reissue') {
                if (($r['deviceRev'] ?? null) !== $device['revision']) throw new Refusal('stale');
                $old = $this->owned('credentials',$r['id'],$owner);
                $this->revision($old,$r);
                if (!in_array($old['state'],['expired','revoked'],true)) throw new Refusal('state');
                $previous = $old['id'];
                if ($this->query('SELECT id FROM m52_credentials WHERE replaces_id=?',[$previous])->fetchColumn()) {
                    throw new Refusal('successor');
                }
            } else {
                $this->revision($device,$r);
            }
            $this->deadline($r['until']);
            if ($this->query('SELECT id FROM m52_credentials WHERE live_device=?',[$device['id']])->fetchColumn()) {
                throw new Refusal('occupied');
            }
            $id = random_int(100000,2147483647);
            $this->query("INSERT INTO m52_credentials(id,employee_id,device_id,state,expires_at,replaces_id)
                VALUES (?,?,?,'active',?,?)", [$id,$owner,$device['id'],$r['until'],$previous]);
            $this->record('credential',$id,1,$op,null,'active');
            return ['id'=>$id,'rev'=>1,'replaces'=>$previous];
        }
        $row = $this->owned('credentials',$r['id'],$owner);
        $this->revision($row,$r);
        $rules = json_decode(file_get_contents(__DIR__.'/rules.json'),true,flags:JSON_THROW_ON_ERROR);
        $rule = $rules['credential'][$op] ?? null;
        if (!$rule || !in_array($row['state'],$rule[0],true)) throw new Refusal('state');
        if (($row['expires_at'] <= $this->now) !== ($op === 'expire')) throw new Refusal('deadline');
        return $this->move('credential',$row,$op,$rule[1]);
    }
}
