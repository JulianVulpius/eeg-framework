class OrderedPartsMixin:
    parts_field = ''
    link_model = None
    owner_name = ''
    part_name = ''

    def create(self, validated_data):
        parts = validated_data.pop(self.parts_field, [])
        owner = super().create(validated_data)
        self._link(owner, parts)
        return owner

    def update(self, instance, validated_data):
        parts = validated_data.pop(self.parts_field, None)
        owner = super().update(instance, validated_data)
        if parts is not None:
            self.link_model.objects.filter(**{self.owner_name: owner}).delete()
            self._link(owner, parts)
        return owner

    def _link(self, owner, parts):
        for order, part in enumerate(parts, start=1):
            self.link_model.objects.create(**{self.owner_name: owner, self.part_name: part, 'order': order})
