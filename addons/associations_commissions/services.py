def commission_members(commission):
    return CommissionMember.objects.filter(commission=commission, active=True)
