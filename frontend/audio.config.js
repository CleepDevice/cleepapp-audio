/**
 * Audio config component
 * Handle audio configuration
 */
angular
.module('Cleep')
.directive('audioConfigComponent', ['toastService', 'audioService', 'cleepService',
function(toast, audioService, cleepService) {

    var audioController = ['$scope', function($scope) {
        var self = this;
        self.volumePlayback = 0;
        self.volumeCapture = 0;
        self.currentDevice = null;
        self.devices = [];

        self.$onInit = function() {
            cleepService.getModuleConfig('audio')
                .then(function(config) {
                    self.setConfig(config);
                });
        };

        /**
         * Set volumes
         */
        self.setVolumes = function() {
            audioService.setVolumes(self.volumePlayback, self.volumeCapture)
                .then(function(resp) {
                    self.volumePlayback = resp.data.playback;
                    self.volumeCapture = resp.data.capture;

                    toast.success('Volume saved successfully');
                });
        };

        /**
         * Set device
         */
        self.setDevice = function(value) {
            var driverName = value != null ? value : self.currentDevice;
            if (!driverName) {
                toast.info('Please select a device');
                return;
            }

            audioService.selectDevice(driverName)
                .then(function() {
                    toast.success('Audio device changed. Cleep will restart in few seconds');
                })
                .finally(function() {
                    //reload module config to get new volumes
                    return cleepService.reloadModuleConfig('audio');
                });
        };

        /**
         * Play test sound
         */
        self.testPlaying = function() {
            audioService.testPlaying()
                .then(function() {
                    toast.success('You should have heard a sound');
                });
        };

        /**
         * Record voice and play it
         */
        self.testRecording = function() {
            toast.loading('Recording 5 seconds...');
            audioService.testRecording()
                .then(function() {
                    toast.success('You will hear your record');
                });
        };

        // set internal members according to received config
        self.setConfig = function(config) {
            if (!config || !config.devices || !config.volumes) {
                return;
            }

            self.volumePlayback = config.volumes.playback;
            self.volumeCapture = config.volumes.capture;
            self.currentDevice = null;

            var devices = [];
            for (var i = 0; i < config.devices.playback.length; i++) {
                var device = config.devices.playback[i];
                var installed = !device.installed ? ' (driver not installed)' : '';
                devices.push({
                    label: device.label + installed,
                    value: device.label,
                    disabled: !device.installed,
                });
                if (device.enabled === true) {
                    self.currentDevice = device.label;
                }
            }
            self.devices = devices;
        };

        /**
         * Watch for config changes
         */
        $scope.$watch(function() {
            return cleepService.modules['audio'] && cleepService.modules['audio'].config;
        }, function(newConfig) {
            if (newConfig) {
                self.setConfig(newConfig);
            }
        }, true);
    }];

    return {
        templateUrl: 'audio.config.html',
        replace: true,
        scope: true,
        controller: audioController,
        controllerAs: '$ctrl',
    };
}]);
