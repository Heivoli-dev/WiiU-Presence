#include <filesystem>
#include <fstream>
#include <malloc.h>
#include <string.h>
#include <thread>

#include <mocha/mocha.h>

#include "config.hpp"
#include "utils.hpp"

/**
    Mandatory plugin information.
    If not set correctly, the loader will refuse to use the plugin.
**/
WUPS_PLUGIN_NAME("WiiUPresence");
WUPS_PLUGIN_DESCRIPTION("Discord WiiU Presence for the Wii U.");
WUPS_PLUGIN_VERSION(VERSION);
WUPS_PLUGIN_AUTHOR("Flaming19 & Heivoli-dev");
WUPS_PLUGIN_LICENSE("GPL");

WUPS_USE_WUT_DEVOPTAB();           // Use the wut devoptabs
WUPS_USE_STORAGE("wiiu_presence"); // Unique id for the storage api

std::jthread tthread;
time_t elapsed;

// WiiU-Presence fork, 2026-12-26. Only send to the configured computer.
void Broadcast(const std::string& packet) {
    if (!config.ip.value || config.ip.value == UINT32_MAX) return;
    int sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (sock < 0) return;
    sockaddr_in dest {};
    dest.sin_family = AF_INET;
    dest.sin_port = htons(config.port.value);
    dest.sin_addr.s_addr = inet_addr(IpToString(config.ip.value).c_str());
    sendto(sock, packet.c_str(), packet.size(), 0, reinterpret_cast<sockaddr*>(&dest), sizeof(dest));
    close(sock);
}

// Aroma starts the worker for the system menu and again on each title.
void GameLoop(std::stop_token stop) {
    std::string app, title;
    unsigned attempt = 0;
    while (!stop.stop_requested()) {
        if (app.empty() || title.empty()) {
            title = ReplaceSlashN(GetAppTitle(ENGLISH, true));
            app = GetXmlTag("shortname_en") == "Health and Safety Information"
                ? "Homebrew Application" : ReplaceSlashN(GetAppTitle(config.lang.value, config.title.value));
            if (config.cod.value && app.find("Call of Duty") != std::string::npos) return;
        }
        if (!app.empty() && !title.empty()) {
            Broadcast("WUP1\n" + std::to_string(time(nullptr) - elapsed) + "\n" + title + "\n" + app);
        }
        // Retry quickly while networking comes up. Keep title transitions responsive.
        int ticks = attempt++ < 5 ? 10 : 50;
        while (ticks-- && !stop.stop_requested())
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
    }
}

void StopPresence() {
    if (tthread.joinable()) {
        tthread.request_stop();
        tthread.join();
    }
}

void StartPresence() {
    if (config.enabled.value && config.ip.value && config.ip.value != UINT32_MAX)
        tthread = std::jthread(GameLoop);
}

void ConfigMenuClosedCallback() {
    StopPresence();
    WUPSStorageAPI::SaveStorage();
    StartPresence();
}

INITIALIZE_PLUGIN() {
    Mocha_InitLibrary();

    WUPSConfigAPIOptionsV1 configOptions = {.name = "WiiU Presence"};
    WUPSConfigAPI_Init(configOptions, ConfigMenuOpenedCallback, ConfigMenuClosedCallback);
    WUPSStorageAPI::GetOrStoreDefault(config.enabled.id, config.enabled.value, config.enabled.def);
    WUPSStorageAPI::GetOrStoreDefault(config.net_id.id, config.net_id.value, config.net_id.def);
    WUPSStorageAPI::GetOrStoreDefault(config.timeset.id, config.timeset.value, config.timeset.def);
    WUPSStorageAPI::GetOrStoreDefault(config.ctrl.id, config.ctrl.value, config.ctrl.def);
    WUPSStorageAPI::GetOrStoreDefault(config.small_img.id, config.small_img.value, config.small_img.def);
    WUPSStorageAPI::GetOrStoreDefault(config.dst.id, config.dst.value, config.dst.def);
    WUPSStorageAPI::GetOrStoreDefault(config.title.id, config.title.value, config.title.def);
    WUPSStorageAPI::GetOrStoreDefault(config.lang.id, config.lang.value, config.lang.def);
    WUPSStorageAPI::GetOrStoreDefault(config.ip.id, config.ip.value, config.ip.def);
    WUPSStorageAPI::GetOrStoreDefault(config.ip_filter.id, config.ip_filter.value, config.ip_filter.def);
    WUPSStorageAPI::GetOrStoreDefault(config.port.id, config.port.value, config.port.def);
    WUPSStorageAPI::GetOrStoreDefault(config.cod.id, config.cod.value, config.cod.def);
    WUPSStorageAPI::SaveStorage();

}

ON_APPLICATION_START() {
    StopPresence();
    elapsed = time(nullptr);
    StartPresence();
}

ON_APPLICATION_REQUESTS_EXIT() {
    StopPresence();
}

DEINITIALIZE_PLUGIN() {
    StopPresence();
    Mocha_DeInitLibrary();
}
