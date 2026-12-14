def migrate(cr, version):
    # Match the marker and the two actors created by the legacy demo seed.
    cr.execute(
        """
        UPDATE parking_ticket AS ticket
           SET data_source = 'demo'
          FROM res_users AS actor
         WHERE (ticket.data_source IS NULL OR ticket.data_source = 'unknown')
           AND ticket.note = %s
           AND ticket.entry_by = actor.id
           AND actor.login IN ('parking.manager', 'parking.staff')
           AND EXISTS (
               SELECT 1 FROM ir_config_parameter
                WHERE key = 'uth_parking.demo_seeded' AND value = '1'
           )
        """,
        ("Dữ liệu trình diễn",),
    )
    cr.execute("UPDATE parking_ticket SET data_source = 'unknown' WHERE data_source IS NULL")
    cr.execute(
        """
        UPDATE parking_payment AS payment
           SET data_source = ticket.data_source
          FROM parking_ticket AS ticket
         WHERE payment.ticket_id = ticket.id
           AND payment.data_source IS DISTINCT FROM ticket.data_source
        """
    )
