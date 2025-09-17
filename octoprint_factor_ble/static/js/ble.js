$(function () {
    function FactorBleViewModel(params) {
      var self = this;
      self.bleName = ko.observable("");
      self.wifiList = ko.observableArray([]);
      self.ssid = ko.observable("");
      self.psk = ko.observable("");
      self.fw = ko.observable({});
  
      self.onBeforeBinding = function () {
        self.getStatus();
      };
  
      self.getStatus = function () {
        $.get(API_BASEURL + "plugin/factor_ble/status", function (r) {
          if (r && r.name) self.bleName(r.name);
          if (r && r.fw) self.fw(r.fw);
        });
      };
  
      self.startBle = function () {
        $.ajax({ url: API_BASEURL + "plugin/factor_ble/ble/start", type: "POST" })
          .done(self.getStatus);
      };
      self.stopBle = function () {
        $.ajax({ url: API_BASEURL + "plugin/factor_ble/ble/stop", type: "POST" })
          .done(self.getStatus);
      };
  
      self.scanWifi = function () {
        $.get(API_BASEURL + "plugin/factor_ble/wifi/scan", function (r) {
          if (r && r.ok) self.wifiList(r.list || []);
        });
      };
  
      self.connectWifi = function () {
        $.ajax({
          url: API_BASEURL + "plugin/factor_ble/wifi/connect",
          type: "POST",
          contentType: "application/json",
          data: JSON.stringify({ ssid: self.ssid(), psk: self.psk() })
        }).done(function () {
          self.getStatus();
        });
      };
  
      self.getFw = function () {
        $.get(API_BASEURL + "plugin/factor_ble/fw?trigger=1", function (r) {
          self.fw(r);
        });
      };
    }
  
    OCTOPRINT_VIEWMODELS.push({
      construct: FactorBleViewModel,
      dependencies: ["settingsViewModel"],
      elements: ["#settings_plugin_factor_ble"]
    });
  });