FLOW_SWITCHES = ('autoTransition', 'blackscreen', 'photodiode', 'pauseEnabled', 'shuffle')


def flow_changes(planned, used):
    if not isinstance(planned, dict) or not isinstance(used, dict):
        return []
    changes = [{'name': name, 'planned': bool(planned.get(name)), 'used': bool(used.get(name))}
               for name in FLOW_SWITCHES if bool(planned.get(name)) != bool(used.get(name))]
    if planned.get('autoTransition') and used.get('autoTransition'):
        before, after = float(planned.get('transitionTimeS') or 0), float(used.get('transitionTimeS') or 0)
        if before != after:
            changes.append({'name': 'transitionTimeS', 'planned': before, 'used': after})
    return changes
