const { getDefaultConfig } = require("expo/metro-config");

/** @type {import('expo/metro-config').MetroConfig} */
const config = getDefaultConfig(__dirname);

// Desactiva búsqueda de workspaces problemáticos
config.watchFolders = [__dirname];

module.exports = config;
