from django.db import models

from eeg_api.file_names import safe_file

from .base import AuditBaseModel


def stimulus_directory_path(instance, filename):
    return f'stimuli/{instance.type.lower()}/{safe_file(filename)}'


class StimulusCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'StimulusCategory'

    def __str__(self):
        return self.name


class Stimulus(AuditBaseModel):
    TYPE_CHOICES = (
        ('AUDIO', 'Audio'),
        ('IMAGE', 'Image'),
        ('VIDEO', 'Video'),
        ('CUSTOM', 'Custom'),
    )
    name = models.CharField(max_length=255, unique=True)
    category = models.ForeignKey(StimulusCategory, on_delete=models.PROTECT, null=True, blank=True)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='AUDIO')

    file = models.FileField(upload_to=stimulus_directory_path, blank=True, null=True)
    duration = models.FloatField(
        blank=True, null=True,
        help_text="Duration in seconds (millisecond precision). Empty = untimed / manual advance."
    )

    description = models.TextField(blank=True, null=True)
    trigger_code = models.CharField(
        max_length=50, blank=True, default='',
        help_text="Own start trigger value (e.g. 11 = happy face). Empty = generic start trigger."
    )

    class Meta:
        db_table = 'Stimulus'

    def __str__(self):
        return self.name


class PlaylistCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'PlaylistCategory'

    def __str__(self):
        return self.name


class Playlist(AuditBaseModel):
    name = models.CharField(max_length=150)
    category = models.ForeignKey(PlaylistCategory, on_delete=models.PROTECT, null=True, blank=True)

    description = models.TextField(blank=True, null=True)

    stimuli = models.ManyToManyField(
        Stimulus,
        through='PlaylistStimulus',
        related_name='playlists'
    )

    class Meta:
        db_table = 'Playlist'

    def __str__(self):
        return self.name


class PlaylistStimulus(models.Model):
    playlist = models.ForeignKey(Playlist, on_delete=models.CASCADE)
    stimulus = models.ForeignKey(Stimulus, on_delete=models.CASCADE)

    order = models.PositiveIntegerField(help_text="Order of the stimulus in the playlist")

    class Meta:
        db_table = 'Playlist_Stimulus'
        ordering = ['order']
        unique_together = ('playlist', 'order')

    def __str__(self):
        return f"{self.playlist.name} - {self.stimulus.name} (Pos: {self.order})"
