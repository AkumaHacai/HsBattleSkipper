using System;
using System.IO;
using System.Runtime.Serialization;
using System.Runtime.Serialization.Json;

namespace HsBattleSkipper.HDT
{
    [DataContract]
    public class PluginSettings
    {
        [DataMember(Name = "language")]
        public string Language { get; set; }

        [DataMember(Name = "size")]
        public double Size { get; set; } = 160;

        [DataMember(Name = "showTooltip")]
        public bool ShowTooltip { get; set; } = true;

        [DataMember(Name = "left")]
        public double Left { get; set; } = double.NaN;

        [DataMember(Name = "top")]
        public double Top { get; set; } = double.NaN;

        public static string DefaultPath => Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            "HearthstoneDeckTracker", "HsBattleSkipper.json");

        public static PluginSettings Load(string path)
        {
            try
            {
                using (var fs = File.OpenRead(path))
                {
                    var serializer = new DataContractJsonSerializer(typeof(PluginSettings));
                    return (PluginSettings)serializer.ReadObject(fs);
                }
            }
            catch
            {
                return new PluginSettings();
            }
        }

        public void Save(string path)
        {
            try
            {
                using (var fs = File.Create(path))
                {
                    var serializer = new DataContractJsonSerializer(typeof(PluginSettings));
                    serializer.WriteObject(fs, this);
                }
            }
            catch (IOException)
            {
            }
        }
    }
}
