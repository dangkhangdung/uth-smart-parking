import unicodedata


def migrate(cr, version):
    # Normalize safe legacy values without merging or renaming a pair of colliding zones.
    cr.execute("SELECT id, code, name FROM parking_zone ORDER BY id")
    codes = {}
    updates = []
    invalid = []
    for zone_id, code, name in cr.fetchall():
        if (not code or not code.strip() or not name or not name.strip()
                or any(unicodedata.category(char).startswith("C") for char in code + name)):
            invalid.append(zone_id)
            continue
        canonical = code.strip().upper()
        codes.setdefault(canonical, []).append(zone_id)
        if canonical != code:
            updates.append((canonical, zone_id))

    collisions = [ids for ids in codes.values() if len(ids) > 1]
    if invalid or collisions:
        raise ValueError(
            f"Rà soát mã hoặc tên khu vực trước khi nâng cấp. Bản ghi không hợp lệ: {invalid}. "
            f"Nhóm bản ghi trùng mã sau chuẩn hóa: {collisions}."
        )
    if updates:
        cr.executemany("UPDATE parking_zone SET code = %s WHERE id = %s", updates)
